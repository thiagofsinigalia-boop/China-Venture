# -*- coding: utf-8 -*-
"""
Módulo de identificação automática de impostos por NCM — China Venture.

FONTES E LIMITAÇÕES (importante manter visível no código):
- IPI: tabela TIPI 2022 (Decreto 11.158/2022 + atualizações), capítulo 84
  (máquinas, bombas, motores, compressores, refrigeração), 274 NCMs reais,
  extraídos do texto oficial da Receita Federal via lefisc.com.br.
  Cobertura: apenas capítulo 84. Outros capítulos ainda não mapeados.
- II (Imposto de Importação): NÃO temos tabela TEC NCM-a-NCM ainda.
  Usamos uma estimativa por FAIXA, baseada no capítulo NCM e na
  natureza do produto (bens de capital/máquinas tendem a II baixo,
  autopeças/eletro tendem a II mais alto). Isso é uma APROXIMAÇÃO,
  não dado oficial — o campo sempre vem marcado como estimado e
  pode ser sobrescrito manualmente pelo usuário antes de calcular.
- PIS (2,1%) e COFINS (9,65%): alíquotas padrão de importação,
  válidas para a generalidade dos produtos (regime não-cumulativo).
- ICMS: varia por estado; usamos o valor informado pelo usuário,
  com 18% como padrão sugerido (comum em SP/PR/RJ para a maioria
  dos NCMs sem substituição tributária).
"""

from tipi_table import TIPI_IPI

# PIS/COFINS padrão de importação (Lei 10.865/2004, regime geral)
PIS_PADRAO = 2.1
COFINS_PADRAO = 9.65
ICMS_PADRAO = 18.0

# Faixas heurísticas de II por capítulo/posição NCM (2 a 4 primeiros dígitos)
# Baseado no padrão observado na TEC: bens de capital e insumos industriais
# tendem a II baixo (0-14%); bens de consumo final tendem a II alto (16-20%)
FAIXAS_II_POR_POSICAO = {
    # Capítulo 84 — máquinas e equipamentos mecânicos
    "8401": 0, "8402": 0, "8403": 0, "8404": 0, "8405": 0,
    "8406": 0, "8407": 14, "8408": 14, "8409": 16,          # motores/partes de motor: alíquota mais alta
    "8410": 0, "8411": 0, "8412": 14, "8413": 12.6,          # bombas
    "8414": 14,                                              # compressores/ventiladores
    "8415": 14,                                              # ar-condicionado
    "8416": 0, "8417": 0,
    "8418": 16,                                               # refrigeração doméstica
    "8419": 14, "8420": 14, "8421": 14, "8422": 14,
    # Faixas genéricas por capítulo, para NCMs fora do 84 (fallback futuro)
    "85": 16,      # elétricos/eletrônicos
    "87": 18,      # autopeças/veículos
    "73": 14,      # obras de ferro/aço
    "94": 18,      # móveis/iluminação
    "95": 20,      # brinquedos/esporte/fitness
}


def limpar_ncm(ncm):
    """Remove pontuação e espaços de um NCM, retorna só dígitos."""
    return "".join(c for c in str(ncm) if c.isdigit())


def identificar_aliquotas(ncm_raw):
    """
    Dado um NCM (com ou sem pontuação), retorna as alíquotas identificadas
    automaticamente, indicando a origem de cada uma (tabela real ou estimativa).

    Retorna dict:
    {
        "ncm": "84099969",
        "encontrado_ipi": True/False,
        "ipi": 3.25,
        "ipi_fonte": "TIPI oficial" | "não encontrado",
        "ii": 16,
        "ii_fonte": "estimativa por faixa",
        "pis": 2.1,
        "cofins": 9.65,
        "icms": 18.0,
        "icms_fonte": "padrão sugerido",
    }
    """
    ncm = limpar_ncm(ncm_raw)

    resultado = {
        "ncm": ncm,
        "encontrado_ipi": False,
        "ipi": 5.0,
        "ipi_fonte": "não encontrado — valor padrão genérico",
        "ii": 14.0,
        "ii_fonte": "estimativa padrão genérica",
        "pis": PIS_PADRAO,
        "cofins": COFINS_PADRAO,
        "icms": ICMS_PADRAO,
        "icms_fonte": "padrão sugerido (ajustável por estado)",
    }

    if len(ncm) != 8:
        resultado["erro"] = "NCM deve ter 8 dígitos"
        return resultado

    # 1. Busca exata na tabela real de IPI
    if ncm in TIPI_IPI:
        resultado["ipi"] = TIPI_IPI[ncm]
        resultado["ipi_fonte"] = "TIPI oficial (Decreto 11.158/2022)"
        resultado["encontrado_ipi"] = True

    # 2. Estima II por posição (4 dígitos), depois capítulo (2 dígitos)
    pos4 = ncm[:4]
    cap2 = ncm[:2]
    if pos4 in FAIXAS_II_POR_POSICAO:
        resultado["ii"] = FAIXAS_II_POR_POSICAO[pos4]
        resultado["ii_fonte"] = "estimativa por posição NCM (capítulo 84)"
    elif cap2 in FAIXAS_II_POR_POSICAO:
        resultado["ii"] = FAIXAS_II_POR_POSICAO[cap2]
        resultado["ii_fonte"] = "estimativa por capítulo NCM"

    return resultado


def estatisticas_cobertura():
    """Retorna info sobre a cobertura atual da tabela, para exibir ao usuário."""
    return {
        "total_ncms_ipi_real": len(TIPI_IPI),
        "capitulos_cobertos_ipi": ["84"],
        "fonte_ipi": "TIPI 2022 (Decreto 11.158/2022), texto oficial Receita Federal",
        "ii_metodo": "estimativa por faixa (não é dado oficial NCM-a-NCM)",
    }
