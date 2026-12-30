"""Exporta as respostas gravadas para CSV (abre direto no Excel em português).

Uso: python exportar.py [arquivo_de_saida.csv]
"""
import sys

from banco import ler

if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else "respostas.csv"
    df = ler()
    if df.empty:
        sys.exit("Ainda não há respostas gravadas.")
    df.to_csv(destino, sep=";", decimal=",", index=False, encoding="utf-8-sig")
    print(f"{len(df)} resposta(s) em {destino}")
