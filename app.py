from flask import Flask, request, jsonify, send_file, render_template
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import io, json
from ncm_lookup import identificar_aliquotas, estatisticas_cobertura

app = Flask(__name__)

# ── ESTILOS ──────────────────────────────────────────────────────────────────
def fill(h): return PatternFill("solid", start_color=h, fgColor=h)
def borda():
    s = Side(style='thin', color="CCCCCC")
    return Border(left=s, right=s, top=s, bottom=s)
def borda_forte():
    s = Side(style='medium', color="888888")
    t = Side(style='thin', color="CCCCCC")
    return Border(left=t, right=t, top=t, bottom=s)
def font(bold=False, size=9, color="1A1A1A", italic=False):
    return Font(name="Arial", bold=bold, size=size, color=color, italic=italic)
def al(h="left", v="center", wrap=False):
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap)
def cw(ws, col, w):
    ws.column_dimensions[get_column_letter(col)].width = w

# ── CÁLCULO ──────────────────────────────────────────────────────────────────
def calcular_importacao(payload):
    cambio       = float(payload["cambio"])
    frete_usd    = float(payload["frete_usd"])
    seguro_usd   = float(payload["seguro_usd"])
    siscomex     = float(payload.get("siscomex", 308.48))
    afrmm        = float(payload.get("afrmm", 0))
    desembaraco  = float(payload.get("desembaraco", 0))
    outras_desp  = float(payload.get("outras_desp", 0))
    outras_frete = float(payload.get("outras_frete", 0))
    armazenagem  = float(payload.get("armazenagem", 0))
    nome_op      = payload.get("nome_operacao", "IMPORTAÇÃO")
    itens        = payload["itens"]

    desp_nac = siscomex + afrmm + desembaraco + outras_desp + outras_frete + armazenagem
    peso_total = sum(float(i["peso"]) for i in itens)

    resultados = []
    for item in itens:
        ncm_str = str(item["ncm"]).strip()
        auto = identificar_aliquotas(ncm_str)

        # Permite que o usuário sobrescreva manualmente qualquer alíquota
        # vinda da identificação automática (campo "override" opcional por item)
        override = item.get("override", {})
        ii_p     = float(override.get("ii",     auto["ii"]))
        ipi_p    = float(override.get("ipi",    auto["ipi"]))
        pis_p    = float(override.get("pis",    auto["pis"]))
        cofins_p = float(override.get("cofins", auto["cofins"]))
        icms_p   = float(override.get("icms",   auto.get("icms", 18.0)))

        vmcv     = float(item["vmcv_total"])
        qtd      = int(item["qtd"])
        peso     = float(item["peso"])
        ratio    = peso / peso_total if peso_total else 0

        frete_i  = frete_usd  * ratio
        seg_i    = seguro_usd * ratio
        desp_i   = desp_nac   * ratio

        vmle = vmcv
        vmld = vmle + frete_i + seg_i

        ii     = vmld * ii_p / 100
        ipi    = (vmld + ii) * ipi_p / 100
        pis    = (vmld + ii + ipi) * pis_p / 100
        cofins = (vmld + ii + ipi) * cofins_p / 100
        icms   = (vmld + ii + ipi + pis + cofins) / (1 - icms_p / 100) * (icms_p / 100)

        total_usd = vmld + ii + ipi + pis + cofins + icms + desp_i / cambio
        total_brl = total_usd * cambio

        resultados.append({
            "desc":    item.get("descricao", ""),
            "ncm":     ncm_str,
            "qtd":     qtd,
            "peso":    peso,
            "vmcv":    vmcv,
            "frete_i": frete_i,
            "seg_i":   seg_i,
            "vmle":    vmle,
            "vmld":    vmld,
            "ii":   ii,   "ii_p":   ii_p,
            "ipi":  ipi,  "ipi_p":  ipi_p,
            "pis":  pis,  "pis_p":  pis_p,
            "cofins": cofins, "cofins_p": cofins_p,
            "icms": icms, "icms_p": icms_p,
            "desp_i":    desp_i,
            "total_usd": total_usd,
            "total_brl": total_brl,
            "cu_usd":    total_usd / qtd if qtd else 0,
            "cu_brl":    total_brl / qtd if qtd else 0,
            "vmcv_u_usd": vmcv / qtd if qtd else 0,
            "vmcv_u_brl": vmcv * cambio / qtd if qtd else 0,
            "ipi_encontrado": auto["encontrado_ipi"],
            "ipi_fonte": auto["ipi_fonte"],
            "ii_fonte": auto["ii_fonte"],
        })

    grand_brl = sum(r["total_brl"] for r in resultados)
    for r in resultados:
        r["pct"] = r["total_brl"] / grand_brl if grand_brl else 0

    vmcv_tot  = sum(r["vmcv"]   for r in resultados)
    frete_tot = frete_usd
    seg_tot   = seguro_usd
    vmld_tot  = vmcv_tot + frete_tot + seg_tot
    ii_tot    = sum(r["ii"]     for r in resultados)
    ipi_tot   = sum(r["ipi"]    for r in resultados)
    pis_tot   = sum(r["pis"]    for r in resultados)
    cof_tot   = sum(r["cofins"] for r in resultados)
    icms_tot  = sum(r["icms"]   for r in resultados)
    sub_tot   = vmld_tot + ii_tot + ipi_tot + pis_tot + cof_tot + icms_tot
    grand_usd = sub_tot + desp_nac / cambio
    grand_brl = grand_usd * cambio

    return {
        "nome_op":   nome_op,
        "cambio":    cambio,
        "itens":     resultados,
        "totais": {
            "vmcv_usd": vmcv_tot,  "vmcv_brl": vmcv_tot * cambio,
            "frete_usd": frete_tot, "frete_brl": frete_tot * cambio,
            "seg_usd":   seg_tot,   "seg_brl":   seg_tot  * cambio,
            "vmld_usd": vmld_tot,  "vmld_brl": vmld_tot * cambio,
            "ii_usd":   ii_tot,    "ii_brl":   ii_tot   * cambio,
            "ipi_usd":  ipi_tot,   "ipi_brl":  ipi_tot  * cambio,
            "pis_usd":  pis_tot,   "pis_brl":  pis_tot  * cambio,
            "cof_usd":  cof_tot,   "cof_brl":  cof_tot  * cambio,
            "icms_usd": icms_tot,  "icms_brl": icms_tot * cambio,
            "sub_usd":  sub_tot,   "sub_brl":  sub_tot  * cambio,
            "desp_nac": desp_nac,
            "grand_usd": grand_usd, "grand_brl": grand_brl,
        },
        "desp_det": {
            "siscomex": siscomex, "afrmm": afrmm,
            "desembaraco": desembaraco, "outras_desp": outras_desp,
            "outras_frete": outras_frete, "armazenagem": armazenagem,
        }
    }

# ── GERAÇÃO DO EXCEL ─────────────────────────────────────────────────────────
def gerar_excel(dados):
    wb = Workbook()
    wb.remove(wb.active)
    cambio = dados["cambio"]
    T = dados["totais"]
    G = T["grand_brl"]

    def p(brl): return brl / G if G else 0

    # ── ABA RESUMO ───────────────────────────────────────────────────────────
    ws = wb.create_sheet("Resumo Geral")
    ws.sheet_view.showGridLines = False
    cw(ws,1,38); cw(ws,2,16); cw(ws,3,16); cw(ws,4,10)

    def hdr(row, txt, bg, fc="FFFFFF", size=11):
        ws.merge_cells(f"A{row}:D{row}")
        c = ws[f"A{row}"]
        c.value = txt; c.font = font(bold=True, size=size, color=fc)
        c.fill = fill(bg); c.alignment = al("center")
        ws.row_dimensions[row].height = 24

    def info(row, lbl, val, fmt=None):
        ws[f"A{row}"] = lbl; ws[f"A{row}"].font = font(bold=True, size=9)
        ws[f"B{row}"] = val; ws[f"B{row}"].font = font(size=9, color="0070C0")
        if fmt: ws[f"B{row}"].number_format = fmt

    def linha(row, lbl, usd, brl, pct=None, bold=False, bg="FFFFFF"):
        for c in range(1,5):
            ws.cell(row,c).fill=fill(bg); ws.cell(row,c).border=borda()
            ws.cell(row,c).font=font(bold=bold,size=9)
        ws.cell(row,1).value=lbl; ws.cell(row,1).alignment=al("left")
        ws.cell(row,2).value=round(usd,2); ws.cell(row,2).number_format='#,##0.00'
        ws.cell(row,2).alignment=al("right")
        ws.cell(row,3).value=round(brl,2); ws.cell(row,3).number_format='#,##0.00'
        ws.cell(row,3).alignment=al("right")
        if pct is not None:
            ws.cell(row,4).value=round(pct,4); ws.cell(row,4).number_format='0.00%'
            ws.cell(row,4).alignment=al("right")

    hdr(1, "CHINA VENTURE — ESTUDO DE CUSTO DE IMPORTAÇÃO", "C8102E", size=12)
    hdr(2, dados["nome_op"], "2C2C2C", size=10)

    r = 4
    info(r,"Câmbio USD → BRL:", cambio, '#,##0.0000'); r+=1
    info(r,"Qtd total de itens:", sum(x["qtd"] for x in dados["itens"])); r+=1
    info(r,"Peso total (kg):", sum(x["peso"] for x in dados["itens"])); r+=2

    for ci,h in enumerate(["DESCRIÇÃO","US$","R$","%"],1):
        c=ws.cell(r,ci,h); c.font=font(bold=True,size=9,color="FFFFFF")
        c.fill=fill("2C2C2C"); c.alignment=al("center"); c.border=borda()
    ws.row_dimensions[r].height=18; r+=1

    linha(r,"VMCV",T["vmcv_usd"],T["vmcv_brl"],p(T["vmcv_brl"]),True,"F2F2F2"); r+=1
    linha(r,"  Acréscimos",0,0); r+=1
    linha(r,"  Deduções",0,0); r+=1
    linha(r,"VMLE",T["vmcv_usd"],T["vmcv_brl"],p(T["vmcv_brl"]),True,"F2F2F2"); r+=1
    linha(r,"  Frete Internacional",T["frete_usd"],T["frete_brl"],p(T["frete_brl"])); r+=1
    linha(r,"  Seguro Internacional",T["seg_usd"],T["seg_brl"],p(T["seg_brl"])); r+=1
    linha(r,"VMLD (Base CIF)",T["vmld_usd"],T["vmld_brl"],p(T["vmld_brl"]),True,"F2F2F2"); r+=1
    linha(r,"  II — Imposto de Importação",T["ii_usd"],T["ii_brl"],p(T["ii_brl"])); r+=1
    linha(r,"  IPI",T["ipi_usd"],T["ipi_brl"],p(T["ipi_brl"])); r+=1
    linha(r,"  PIS",T["pis_usd"],T["pis_brl"],p(T["pis_brl"])); r+=1
    linha(r,"  COFINS",T["cof_usd"],T["cof_brl"],p(T["cof_brl"])); r+=1
    linha(r,"  ICMS",T["icms_usd"],T["icms_brl"],p(T["icms_brl"])); r+=1
    linha(r,"SUBTOTAL",T["sub_usd"],T["sub_brl"],p(T["sub_brl"]),True,"FFE4E4"); r+=1
    linha(r,"  Despesas Nacionais (*)",T["desp_nac"]/cambio,T["desp_nac"],p(T["desp_nac"])); r+=1
    linha(r,"TOTAL GERAL",T["grand_usd"],T["grand_brl"],1.0,True,"FFE4E4"); r+=2

    ws[f"A{r}"]="* Despesas nacionais:"; ws[f"A{r}"].font=font(bold=True,size=9,italic=True); r+=1
    D = dados["desp_det"]
    for lbl,val in [("Taxa Siscomex",D["siscomex"]),("AFRMM",D["afrmm"]),
                    ("Desembaraço aduaneiro",D["desembaraco"]),
                    ("Outras despesas",D["outras_desp"]),
                    ("Outras taxas frete intl.",D["outras_frete"]),
                    ("Previsão de armazenagem",D["armazenagem"])]:
        ws[f"A{r}"]=f"  — {lbl}"; ws[f"A{r}"].font=font(size=9,italic=True)
        ws[f"B{r}"]=val; ws[f"B{r}"].font=font(size=9)
        ws[f"B{r}"].number_format='#,##0.00'; r+=1

    # ── ABA ITENS ────────────────────────────────────────────────────────────
    ws2 = wb.create_sheet("Itens Detalhados")
    ws2.sheet_view.showGridLines = False

    cols = [
        ("Nº",4),("NCM",12),("Descrição",26),("Qtd",7),("Peso kg",10),
        ("VMCV Unit USD",13),("VMCV Unit BRL",13),
        ("VMCV Tot USD",13),("VMCV Tot BRL",13),
        ("Frete USD",11),("Seguro USD",11),
        ("VMLD USD",12),("VMLD BRL",12),
        ("II %",7),("II USD",11),("II BRL",11),
        ("IPI %",7),("IPI USD",11),("IPI BRL",11),
        ("PIS %",7),("PIS USD",11),("PIS BRL",11),
        ("COFINS %",9),("COFINS USD",12),("COFINS BRL",12),
        ("ICMS %",8),("ICMS USD",12),("ICMS BRL",12),
        ("Desp Nac BRL",13),
        ("Total USD",13),("Total BRL",13),("% Total",8),
        ("C.Unit USD",12),("C.Unit BRL",12),
    ]
    for ci,(h,w) in enumerate(cols,1):
        cw(ws2,ci,w)
        c=ws2.cell(1,ci,h); c.font=font(bold=True,size=8,color="FFFFFF")
        c.fill=fill("2C2C2C"); c.alignment=al("center",wrap=True); c.border=borda()
    ws2.row_dimensions[1].height=32

    pct_cols={14,17,20,23,26}
    for ri,x in enumerate(dados["itens"],2):
        bg="F2F2F2" if ri%2==0 else "FFFFFF"
        vals=[
            ri-1, x["ncm"], x["desc"], x["qtd"], x["peso"],
            x["vmcv_u_usd"], x["vmcv_u_brl"],
            x["vmcv"], x["vmcv"]*cambio,
            x["frete_i"], x["seg_i"],
            x["vmld"], x["vmld"]*cambio,
            x["ii_p"],  x["ii"],  x["ii"]*cambio,
            x["ipi_p"], x["ipi"], x["ipi"]*cambio,
            x["pis_p"], x["pis"], x["pis"]*cambio,
            x["cofins_p"], x["cofins"], x["cofins"]*cambio,
            x["icms_p"],   x["icms"],   x["icms"]*cambio,
            x["desp_i"],
            x["total_usd"], x["total_brl"], x["pct"],
            x["cu_usd"], x["cu_brl"],
        ]
        for ci,v in enumerate(vals,1):
            c=ws2.cell(ri,ci,round(v,4) if isinstance(v,float) else v)
            c.fill=fill(bg); c.border=borda(); c.font=font(size=8)
            if ci in pct_cols: c.number_format='0.00'
            elif ci==32: c.number_format='0.00%'
            elif isinstance(v,float): c.number_format='#,##0.00'
            c.alignment=al("center" if ci in(1,4) else "right" if isinstance(v,(int,float)) and ci>3 else "left")

    # linha total
    tr=len(dados["itens"])+2
    for ci in range(1,len(cols)+1):
        ws2.cell(tr,ci).fill=fill("FFE4E4"); ws2.cell(tr,ci).border=borda()
    ws2.cell(tr,3,"TOTAL GERAL").font=font(bold=True,size=8)
    ws2.cell(tr,4,sum(x["qtd"] for x in dados["itens"])).font=font(bold=True,size=8)
    ws2.cell(tr,4).alignment=al("center")
    for ci,val in [(8,T["vmcv_usd"]),(9,T["vmcv_brl"]),(30,T["grand_usd"]),(31,T["grand_brl"])]:
        c=ws2.cell(tr,ci,round(val,2)); c.font=font(bold=True,size=8)
        c.number_format='#,##0.00'; c.alignment=al("right")

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf

# ── ROTAS ────────────────────────────────────────────────────────────────────
@app.route("/identificar_ncm", methods=["POST"])
def identificar_ncm_route():
    try:
        payload = request.get_json()
        ncm = payload.get("ncm", "")
        resultado = identificar_aliquotas(ncm)
        return jsonify({"ok": True, "resultado": resultado})
    except Exception as e:
        return jsonify({"ok": False, "erro": str(e)}), 400

@app.route("/cobertura", methods=["GET"])
def cobertura_route():
    return jsonify(estatisticas_cobertura())

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/calcular", methods=["POST"])
def calcular():
    try:
        payload = request.get_json()
        dados = calcular_importacao(payload)
        return jsonify({"ok": True, "dados": dados})
    except Exception as e:
        return jsonify({"ok": False, "erro": str(e)}), 400

@app.route("/exportar", methods=["POST"])
def exportar():
    try:
        payload = request.get_json()
        dados = calcular_importacao(payload)
        buf = gerar_excel(dados)
        nome = dados["nome_op"].replace(" ","_").upper()
        return send_file(buf, as_attachment=True,
                         download_name=f"CUSTO_{nome}.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as e:
        return jsonify({"ok": False, "erro": str(e)}), 400

if __name__ == "__main__":
    app.run(debug=True, port=5000)
