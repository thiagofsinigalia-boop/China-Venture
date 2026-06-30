# China Venture — Estudo de Custo de Importação

Sistema web para cálculo automático de custo de importação com identificação
automática de NCM (II, IPI, PIS, COFINS, ICMS) e exportação para Excel.

## O que já funciona

- Você digita o NCM de cada item da fatura e o sistema preenche
  automaticamente o IPI (tabela real da TIPI, 274 NCMs do capítulo 84 —
  máquinas, bombas, motores, compressores, refrigeração) e estima o II
  por faixa (ainda não é uma tabela oficial NCM-a-NCM completa).
- PIS (2,1%) e COFINS (9,65%) já vêm no padrão de importação.
- Qualquer alíquota pode ser corrigida manualmente, item por item,
  sem perder a praticidade do preenchimento automático.
- Calcula o estudo de custo completo (VMCV, VMLE, VMLD, impostos,
  despesas nacionais, total) e gera um Excel para download, com
  resumo geral e detalhamento por item.

## Limitação importante (seja transparente com a equipe)

O **II (Imposto de Importação)** ainda não tem uma tabela oficial
completa integrada — é uma estimativa por faixa baseada no tipo de
produto. Sempre confira o II antes de fechar uma operação real,
usando o valor exato dos seus PDFs ou do sistema NCMWeb que vocês
já usam. O campo fica destacado em amarelo quando é uma estimativa.

O IPI da tabela cobre hoje apenas o **capítulo 84** (máquinas e
equipamentos mecânicos). Outros capítulos (85 elétricos, 87 autopeças,
73 ferramentas, 94/95 utilidades/fitness) ainda usam um valor padrão
genérico até serem mapeados.

---

## Como colocar online (passo a passo, gratuito)

### 1. Crie uma conta no Render
Acesse **render.com** e crie uma conta gratuita (pode usar GitHub ou e-mail).

### 2. Suba os arquivos para o GitHub
1. Crie uma conta gratuita em **github.com** (se ainda não tiver).
2. Crie um novo repositório, por exemplo `china-venture-custos`.
3. Faça upload de todos os arquivos desta pasta (`app.py`, `ncm_lookup.py`,
   `tipi_table.py`, `requirements.txt`, `Procfile`, e a pasta `templates/`
   inteira) para esse repositório. Você pode arrastar os arquivos
   diretamente na interface do GitHub (botão "Add file" → "Upload files").

### 3. Conecte o Render ao GitHub
1. No Render, clique em **New +** → **Web Service**.
2. Conecte sua conta do GitHub e selecione o repositório que você criou.
3. Configure:
   - **Name**: `china-venture-custos` (ou o nome que preferir)
   - **Region**: escolha a mais próxima (Oregon costa-oeste é padrão)
   - **Branch**: `main`
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Instance Type**: `Free`
4. Clique em **Create Web Service**.

### 4. Aguarde o deploy
O Render vai instalar as dependências e subir o site automaticamente.
Leva de 3 a 5 minutos na primeira vez. Quando terminar, você verá um
link parecido com:

```
https://china-venture-custos.onrender.com
```

Esse link fica permanente e pode ser compartilhado com a equipe.

### Observação sobre o plano gratuito
No plano gratuito do Render, o site "dorme" após 15 minutos sem uso e
demora cerca de 30 segundos para acordar na próxima visita. Para uso
profissional contínuo, considere o plano pago (a partir de US$ 7/mês),
que mantém o site sempre ativo.

---

## Rodando localmente (para testar antes de subir)

Se tiver Python instalado no seu computador:

```bash
pip install -r requirements.txt
python app.py
```

Depois acesse `http://localhost:5000` no navegador.
