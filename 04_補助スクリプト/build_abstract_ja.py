# -*- coding: utf-8 -*-
"""研究論文要旨（和文）の Word ファイルを作る：05_…/07_学習結果報告書作成_261015/研究論文要旨/研究論文要旨（和文）_完成版.docx
使い方（リポジトリ直下で）：
  uv run python 04_補助スクリプト/build_abstract_ja.py                （完成版の名前で書き出す）
  uv run python 04_補助スクリプト/build_abstract_ja.py --out <docx>    （試しの書き出し）
  PDF にする：pwsh -NoProfile -File 04_補助スクリプト/docx_to_pdf.ps1 <docx> <pdf>
- 書式は、元の「研究論文要旨（和文）.pdf」（Word で作った書式）に合わせた（題・黒枠・見出し・右下の 2020.10 の位置、ＭＳ 明朝 12 pt 太字、行送り）。
- 文の中の誤差の数値は、最新の学習結果の CSV（勾配法版と MCMC 版の両方）と照合し、合わなければ止まる。
- 同じ名前のファイルがあれば、上書きせずに止まる。
- 2026-12-11：この後、ユーザーが Word を手で直し、完成版2 になった。この中の文は最初の版のままなので、作り直しには使わない。
パッケージは足さず、docx（zip の中の XML）を標準ライブラリだけで書く。"""
import argparse
import csv
import glob
import math
import os
import sys
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "05_材料ごとの機械学習データと予測検証データ")
OUT_DIR = os.path.join(BASE, "07_学習結果報告書作成_261015", "研究論文要旨")

# ---------------------------------------------------------------- 文（ここを直す）
LABEL = "〔要旨〕（ＭＳ明朝・12pt・1000字程度）"
P1 = ("近年、射出成形金型の設計において、射出成形CAEソフトウェアが広く利用されている。射出成形現象が徐々に解明され、その結果に基づき、"
      "ソフトウェアの数値解析モデルの改良が加えられ、シミュレーションの予測精度が向上してきた。しかし、実際の成形現象を完全にシミュレートできる域には"
      "達していないのが実状である。その原因の一つとして、樹脂粘度モデルに改善の余地が残されていることが挙げられる。そこで本研究では、射出成形工程において"
      "得られた計測データと機械学習を用いて、新たなデータ駆動型樹脂粘度モデルを構築する方法を提案することで、射出成形CAEの予測精度の向上をはかることを"
      "目的としている。")                                                                   # 元の要旨の段落のまま（変えない）
P2 = ("まず、金型内を流れる樹脂の圧力と温度を計測できる金型を設計・製作した。この金型を用いて、ポリプロピレン（PP）、PPに粉砕材を25wt%混ぜた"
      "リサイクルPP、ポリスチレン（GPPS）の3材料について、加熱シリンダ温度、射出率、キャビティ厚みを変えた成形実験を行い、計測した圧力などから"
      "樹脂の粘度を求めた。次に、これらのデータを、機械学習の一手法であるガウス過程回帰で学習し、樹脂粘度モデルを構築した。従来の粘度モデルが粘度の値だけを"
      "示すのに対し、この手法では、予測のばらつきの幅も同時に求められる。また、温度によって粘度が変化する樹脂の性質も、モデルに組み込んだ。")
P3 = ("その結果、樹脂が速く流れるほど粘度が下がる性質を再現し、計測データの少ない領域ほど予測のばらつきの幅が広がる、妥当なモデルが得られた。さらに、"
      "学習に用いていない射出率の条件で予測精度を検証したところ、平均的な予測誤差は、PPで約27%、リサイクルPPで約22%、GPPSで約13%であり、3材料とも30%以内で"
      "粘度を予測できた。特に、高射出率側の誤差は5～7%と小さかった。以上より、射出成形工程の計測データと機械学習を用いて、"
      "樹脂粘度とそのばらつきを予測するモデルを構築できることを示した。今後は、誤差が大きかった低射出率側の予測精度の向上と、"
      "射出成形CAEへの組み込みが課題である。")
SUMMARY_HEAD = "【要約】"
SUMMARY = ["金型内で樹脂の圧力と温度を計測し、3材料の樹脂粘度データを収集した。",
           "ガウス過程回帰により、粘度とばらつきの幅を同時に予測するモデルを構築した。",
           "学習に用いていない射出率でも、平均30%以内の誤差で粘度を予測できた。"]
BOX = ["所属などを書くスペース", "このスペースの幅や高さは固定するため、編集しない"]
BOLD = True                                                                               # 元の要旨の本文が太字なので合わせる

# ---------------------------------------------------------------- 数値の照合
EXPECT = {"全体": {"PP": 27, "MIX": 22, "GPPS": 13}, "高速側": (5, 7)}
RES = {"PP": ("01_バージンPP再々実験(データと結果)", "01_学習結果", "4回目_01_バージンPP再々実験_学習結果"),
       "MIX": ("02_粉砕材混合PP実験(データと結果)", "02_学習結果", "5回目_02_粉砕材混合PP実験_学習結果"),
       "GPPS": ("03_GPPS実験(データと結果)", "03_学習結果", "3回目_03_GPPS実験_学習結果")}


def check_numbers():
    for suffix in ("", "_MCMC"):
        for mat, (a, b, c) in RES.items():
            pat = os.path.join(glob.escape(os.path.join(BASE, a, b, c + suffix, "全ショット版", "全厚み総合")), "*", "予測検証_3data_指標.csv")
            hits = [p for p in glob.glob(pat) if "Tset_Arr" in p]
            assert len(hits) == 1, f"CSV が 1 つに決まらない：{mat}{suffix} {hits}"
            with open(hits[0], encoding="utf-8-sig") as f:
                pct = {r["範囲"]: 100 * (math.exp(float(r["RMSE"])) - 1) for r in csv.DictReader(f) if "Tset" in r["モデル"]}
            lo, hi = EXPECT["高速側"]
            # 全体は文で「約」と書いているので、1% 未満の差は許す（粉砕材混合PP の MCMC 版は 21.5%）
            ok = abs(pct["全体"] - EXPECT["全体"][mat]) < 1 and lo <= round(pct["高速側"]) <= hi
            print(f"  {mat}{suffix}: 全体 {pct['全体']:.1f}%・低速側 {pct['低速側']:.1f}%・高速側 {pct['高速側']:.1f}% … {'OK' if ok else '文の数値と合わない'}")
            if not ok:
                sys.exit("文の数値が CSV と合わないので止めた。")


# ---------------------------------------------------------------- docx の部品（長さは twip ＝ 1/20 pt）
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
LINE = 355                                                                                # 行送り 17.75 pt（元の PDF の実測）
TITLE_H = 480                                                                             # 題の行の高さ 24 pt
BOX_W, BOX_H = 9690, 2610                                                                 # 黒枠 484.5 × 130.5 pt（元の PDF の実測）
TOP = 1545 - TITLE_H                                                                      # 黒枠の上端を紙の上から 77.25 pt に
LEFT = 1134                                                                               # 左右の余白 56.7 pt（20 mm）
BOX_IND = -54                                                                             # 黒枠の左端を 54 pt に
MINCHO, KAISHO = "ＭＳ 明朝", "HG正楷書体-PRO"


def rpr(size, bold=False, font=MINCHO, color=None, spacing=None):
    s = f'<w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}" w:hint="eastAsia"/>'
    s += "<w:b/>" if bold else ""
    s += f'<w:color w:val="{color}"/>' if color else ""
    s += f'<w:spacing w:val="{spacing}"/>' if spacing else ""
    return s + f'<w:sz w:val="{size * 2:g}"/><w:szCs w:val="{size * 2:g}"/><w:lang w:eastAsia="ja-JP"/></w:rPr>'


def para(text, size=12, bold=BOLD, jc="both", ind="", line=LINE, before=0, **kw):
    p = (f'<w:p><w:pPr><w:kinsoku/><w:overflowPunct/><w:autoSpaceDE w:val="0"/><w:autoSpaceDN w:val="0"/><w:snapToGrid w:val="0"/>'
         f'<w:spacing w:before="{before}" w:after="0" w:line="{line}" w:lineRule="exact"/>{ind}<w:jc w:val="{jc}"/></w:pPr>')
    return p + f'<w:r>{rpr(size, bold, **kw)}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def box():
    cell = "".join(para(t, 14, False, "center", font=KAISHO, color="FFFFFF", line=367, spacing=-34) for t in BOX)
    return (f'<w:tbl><w:tblPr><w:tblW w:w="{BOX_W}" w:type="dxa"/><w:tblInd w:w="{BOX_IND}" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
            f'<w:tblCellMar><w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{BOX_W}"/></w:tblGrid><w:tr><w:trPr><w:cantSplit/><w:trHeight w:val="{BOX_H}" w:hRule="exact"/></w:trPr>'
            f'<w:tc><w:tcPr><w:tcW w:w="{BOX_W}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="000000"/><w:vAlign w:val="center"/></w:tcPr>'
            f'{cell}</w:tc></w:tr></w:tbl>')


def document():
    first = '<w:ind w:firstLineChars="100" w:firstLine="240"/>'
    hang = '<w:ind w:left="240" w:hanging="240"/>'
    body = [para("研究論文要旨", 16, True, "center", line=TITLE_H, spacing=-31), box(), para(LABEL)]
    body += [para(t, ind=first) for t in (P1, P2, P3)]
    body += [para(SUMMARY_HEAD, before=LINE // 2)] + [para("・" + t, ind=hang) for t in SUMMARY]
    sect = (f'<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/>'
            f'<w:pgMar w:top="{TOP}" w:right="{LEFT}" w:bottom="1134" w:left="{LEFT}" w:header="0" w:footer="260" w:gutter="0"/></w:sectPr>')
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{"".join(body)}{sect}</w:body></w:document>'


def write_docx(path):
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    ct, rel = "application/vnd.openxmlformats-officedocument.wordprocessingml", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    files = {
        "[Content_Types].xml": f'{head}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        + "".join(f'<Override PartName="/word/{n}.xml" ContentType="{ct}.{t}+xml"/>' for n, t in
                  [("document", "document.main"), ("styles", "styles"), ("settings", "settings"), ("footer1", "footer")]) + "</Types>",
        "_rels/.rels": f'{head}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": f'{head}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(f'<Relationship Id="rId{i}" Type="{rel}/{t}" Target="{n}.xml"/>' for i, t, n in
                  [(1, "styles", "styles"), (2, "settings", "settings"), (3, "footer", "footer1")]) + "</Relationships>",
        "word/document.xml": document(),
        "word/footer1.xml": f'{head}<w:ftr {W}>{para("2020.10", 10.5, False, "right", line=240, spacing=-17)}</w:ftr>',
        "word/styles.xml": f'{head}<w:styles {W}><w:docDefaults><w:rPrDefault>{rpr(12)}</w:rPrDefault><w:pPrDefault/></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="a"><w:name w:val="Normal"/><w:qFormat/></w:style></w:styles>',
        "word/settings.xml": f'{head}<w:settings {W}><w:characterSpacingControl w:val="compressPunctuation"/><w:compat>'
        '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>'
        '<w:themeFontLang w:val="en-US" w:eastAsia="ja-JP"/></w:settings>',
    }
    with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as z:                            # "x"：同じ名前のファイルがあれば止まる
        for name, text in files.items():
            z.writestr(name, text.encode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "研究論文要旨（和文）_完成版.docx"))
    out = os.path.abspath(ap.parse_args().out)
    print("文の数値と CSV の照合：")
    check_numbers()
    parts = [len(P1), len(P2), len(P3), sum(len("・" + t) for t in SUMMARY)]
    print("字数：", dict(zip(["背景・目的", "方法", "結果・課題", "箇条書き"], parts)), "合計", sum(parts))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    write_docx(out)
    print("書き出した：", out)


if __name__ == "__main__":
    main()
