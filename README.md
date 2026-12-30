# Questionário de autoavaliação da maturidade analítica (piloto)

Versão on-line do questionário do Apêndice A da tese, para áreas de Controladoria e FP&A de instituições
financeiras. São 40 perguntas em quatro dimensões, com resultado imediato.

## Duas versões

- **Página HTML (`index.html`):** abre no navegador, sem instalar nada. As respostas não são gravadas nem enviadas.
  Publicada pelo GitHub Pages em https://lid-js.github.io/Survey_Controladoria_FPA/
- **Aplicativo em Python (`app.py`):** pode gravar as respostas em um banco local. As instruções estão abaixo.

As duas usam as mesmas perguntas e a mesma pontuação.

## Como rodar o aplicativo

Precisa do Python 3.10 ou mais novo. No Windows, dentro da pasta do projeto:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

A página abre em http://localhost:8501. Para encerrar, use Ctrl+C no terminal.

Por padrão é uma demonstração, e **nenhuma resposta é gravada**. Para gravar, defina a variável antes de rodar. No
Windows: `set QUESTIONARIO_GRAVAR=1`.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `app.py` | Páginas do questionário e do resultado |
| `perguntas.json` | Perguntas, alternativas e instruções. Para mudar um texto, edite aqui e aumente a `versao` |
| `modelo.html` e `gerar_html.py` | Geram o `index.html`. Rode `python gerar_html.py` depois de mudar o `perguntas.json` |
| `modelos.py` | Regras de validação de uma resposta |
| `pontuacao.py` | Pontuação e estágios |
| `banco.py` | Grava e lê as respostas em `dados/respostas.db` (SQLite) |
| `exportar.py` | Gera um CSV com todas as respostas e pontuações: `python exportar.py` |
| `testes.py` | Testes: `pip install pytest` e depois `python -m pytest testes.py` |

## Pontuação

A pontuação da dimensão é a média das respostas multiplicada por cinco, até 25 pontos. A geral é a soma das quatro
dimensões, até 100. Perguntas marcadas como "Não se aplica à área" ficam fora da média.

| Estágio | Dimensão | Geral |
|---|---|---|
| Inicial | menos de 7,5 | menos de 30 |
| Emergente | 7,5 a menos de 12,5 | 30 a menos de 50 |
| Estabelecido | 12,5 a menos de 17,5 | 50 a menos de 70 |
| Maduro | 17,5 a menos de 22,5 | 70 a menos de 90 |
| Avançado | 22,5 ou mais | 90 ou mais |

## Créditos

Questionário do Apêndice A da tese de Lidiano de Jesus Santos (Fucape). As perguntas O1, O5, I1, I2, I4, A1 e A3
adaptam também as alternativas do questionário de maturidade analítica do TDWI (2023). A origem das demais está na
seção 3.5 do Artigo 4.

## Limites

- O instrumento ainda não foi validado e não serve para comparar instituições.
- O piloto não tem senha. Quem tiver o endereço pode abrir.
- Quando a gravação está ligada, as respostas ficam no computador que roda o programa e não vão para o Git. Faça cópia da pasta `dados`.
- Em hospedagem gratuita, o arquivo do banco pode ser apagado quando o app reinicia. Para coleta on-line, use um
  banco externo, como o PostgreSQL.
