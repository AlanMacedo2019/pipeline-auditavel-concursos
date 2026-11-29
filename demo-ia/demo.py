"""Busca de evidências em atos fictícios, sem dependências externas."""
import argparse
import json
import math
import re
import unicodedata
from urllib.request import Request, urlopen

ATOS = (
    ("EDITAL-001", "001", "edital",
     "O Edital 001 abre 10 vagas para Analista de Dados. As inscrições encerram em 12 de maio."),
    ("RET-001", "001", "retificação",
     "A Retificação 001 altera a data de encerramento das inscrições do Edital 001 para 19 de maio. As demais regras permanecem vigentes."),
    ("EDITAL-002", "002", "edital",
     "O Edital 002 abre 4 vagas para Técnico Administrativo. As inscrições encerram em 3 de junho."),
)
CASOS = (
    ("Quantas vagas tem o Edital 001?", "EDITAL-001", "10 vagas"),
    ("Qual o prazo de inscrição vigente no Edital 001?", "RET-001", "19 de maio"),
    ("Qual o salário do Edital 001?", None, None),
)


def palavras(texto):
    sem_acentos = ''.join(c for c in unicodedata.normalize('NFD', texto.casefold())
                         if not unicodedata.combining(c))
    return set(re.findall(r'[a-z0-9]+', sem_acentos))


def similaridade(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b) or 1)


def ollama(endpoint, payload):
    request = Request('http://127.0.0.1:11434/api/' + endpoint,
                      data=json.dumps(payload).encode(),
                      headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=90) as response:
        return json.load(response)


def responder(pergunta, embeddings=None, modelo=None):
    termos = palavras(pergunta)
    numeros = {t for t in termos if t.isdecimal()}
    candidatos = [ato for ato in ATOS if not numeros or ato[1] in numeros]
    # O escopo deste corpus cobre somente vagas e prazo de inscrição.
    prazo = bool(termos & {'prazo', 'encerramento', 'data', 'quando'}) and bool(
        termos & {'inscricoes', 'inscricao'})
    vagas = 'vagas' in termos
    if not candidatos or prazo == vagas or termos & {'salario', 'remuneracao', 'salarios'}:
        return {'status': 'sem_evidencia', 'resposta': 'O corpus não sustenta uma resposta.'}

    if prazo:
        retificados = {ato[1] for ato in candidatos if ato[2] == 'retificação'}
        candidatos = [ato for ato in candidatos if ato[2] == 'retificação' or ato[1] not in retificados]
    else:
        candidatos = [ato for ato in candidatos if ato[2] == 'edital']
    if len({ato[1] for ato in candidatos}) != 1:
        return {'status': 'sem_evidencia', 'resposta': 'Indique um edital específico.'}

    if embeddings:
        vetores = ollama('embed', {'model': embeddings,
                                  'input': [pergunta, *(ato[3] for ato in candidatos)]})['embeddings']
        consulta, *documentos = vetores
        ato = max(zip(candidatos, documentos), key=lambda item: similaridade(consulta, item[1]))[0]
    else:
        ato = max(candidatos, key=lambda item: len(termos & palavras(item[3])))

    sentencas = re.split(r'(?<=\.)\s+', ato[3])
    marcadores = {'encerramento', 'encerram'} if prazo else {'vagas'}
    evidencia = next((s for s in sentencas if marcadores & palavras(s)), None)
    if evidencia is None:
        return {'status': 'sem_evidencia', 'resposta': 'O documento não contém o trecho esperado.'}

    resultado = {'status': 'respondido', 'fonte_ficticia': ato[0], 'trecho': evidencia}
    if modelo:
        prompt = ('Responda em português, usando exclusivamente o trecho fictício abaixo. '
                  'Não acrescente fatos. Responda em uma frase.\n'
                  f'Trecho: {evidencia}\nPergunta: {pergunta}')
        resultado['rascunho_para_revisao'] = ollama(
            'generate', {'model': modelo, 'prompt': prompt, 'stream': False})['response'].strip()
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument('--demo', action='store_true', help='executa os três cenários')
    modo.add_argument('--pergunta')
    parser.add_argument('--embeddings', metavar='MODELO')
    parser.add_argument('--modelo', metavar='MODELO')
    args = parser.parse_args()
    if args.pergunta:
        resultado = responder(args.pergunta, args.embeddings, args.modelo)
    else:
        resultado = []
        for pergunta, fonte, trecho in CASOS:
            resposta = responder(pergunta, args.embeddings, args.modelo)
            esperado = (resposta.get('fonte_ficticia') == fonte and trecho in resposta.get('trecho', '')
                        if fonte else resposta['status'] == 'sem_evidencia')
            if not esperado:
                raise SystemExit(f'Cenário falhou: {pergunta}')
            resultado.append({'pergunta': pergunta, **resposta})
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
