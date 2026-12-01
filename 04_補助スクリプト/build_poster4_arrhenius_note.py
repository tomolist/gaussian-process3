# -*- coding: utf-8 -*-
"""アレニウスの式の普段の使い方と、ポスター4 のモデルでの使い方の違い（変数の意味・位置と、それが正しいか）を、A4 の資料（PDF と tex）にする
（2026-11-18 のユーザーの依頼）。

- 数値は、台本・質問対策と同じく build_poster4_talk.load() で、3 材料の最新の学習結果の CSV から読む（文の前提の確かめも、そこで行う）。
  質問対策の番号は build_poster4_talk.QA の質問の文から探す。
- 見かけの流動曲線の傾き s（同じ加熱シリンダ温度・厚みの中で、条件の平均の ln η を ln γ̇ で直線回帰した傾き）と、
  樹脂温度最高値 − 加熱シリンダ温度の範囲は、学習データ（5data）から計算する。
- 同じ名前のファイルがあれば止める（上書きしない）。LuaLaTeX は _tmp/poster4_arrhenius/<日時>/ で動かし、できた tex と PDF をコピーする。

使い方（リポジトリ直下で）: uv run python 04_補助スクリプト/build_poster4_arrhenius_note.py [--out <フォルダ>]
  （既定：build_poster4_talk.OUT_DEFAULT〔05_…/07_学習結果報告書作成_261015/ポスター/完成版の添削と複数デザイン/ポスター4_発表報告/〕）
"""
import argparse
import datetime
import math
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import build_poster4_shift_qa as sq  # noqa: E402
import build_poster4_talk as bt  # noqa: E402
import report_common as rc  # noqa: E402

STEM = "ポスター4_アレニウスの式の普段の使い方と今回の使い方"
MAT_JA = {"PP": "バージンPP", "MIX": "リサイクルPP", "GPPS": "バージンGPPS"}
QS = {"wlf": "アレニウスの式とは何か", "ewhat": "係数 E（", "vh": "縦のずれと横のずれは", "mc": "マスターカーブ", "e3": "係数の値は？",
      "tset": "ガウス過程の入力に入っている", "tff": "なぜ樹脂温度ではなく", "form": "機械学習を行う前に定義", "kern": "カーネル関数は何を使い"}


def check(cond, msg):
    if not cond:
        sys.exit(f"文の前提が結果と合わない：{msg}（スクリプトの文を見直す）")


def flow_slopes(m):
    """見かけの流動曲線の傾き s：学習データ（5data）の条件の平均で、(加熱シリンダ温度, 厚み) ごとに ln η を ln γ̇ で直線回帰した傾き（3 点以上の組）"""
    tr = bt.rd(bt.TRAIN_CSV[m])
    tr = tr[(tr[bt.C_ETA] > 0) & (tr[bt.C_GD] > 0)].copy()
    tcol = [c for c in tr.columns if "加熱シリンダ温度" in c][0]
    vcol = [c for c in tr.columns if c.startswith("射出速度")][0]
    tr["le"], tr["lg"] = np.log(tr[bt.C_ETA]), np.log(tr[bt.C_GD])
    g = tr.groupby([tcol, "キャビ厚", vcol])[["le", "lg"]].mean().reset_index()
    return [float(np.polyfit(s["lg"], s["le"], 1)[0]) for _, s in g.groupby([tcol, "キャビ厚"]) if len(s) >= 3]


def build(N, raw):
    V = {}
    for key, part in QS.items():
        hit = [i for i, (_, _, q, _, _) in enumerate(bt.QA, 1) if part in q]
        check(len(hit) == 1, f"質問対策の質問「{part}」がちょうど 1 つ")
        V[f"Q_{key}"] = f"Q{hit[0]}"
    # 見かけの流動曲線の傾き
    sl = {m: flow_slopes(m) for m in bt.MATS}
    med = {m: float(np.median(v)) for m, v in sl.items()}
    check(all(v < -1 for v in med.values()), "見かけの流動曲線の傾きの中央値は、3 材料とも −1 より急")
    allv = [x for v in sl.values() for x in v]
    V["SMED"] = "、".join(f"{MAT_JA[m]} {bt.sgn(v, 2)}" for m, v in med.items())
    V["SRANGE"] = f"{bt.sgn(min(allv), 1)}〜{bt.sgn(max(allv), 1)}"
    V["NSTEEP"] = f"{sum(x < -1 for x in allv)}"
    V["NSL"] = f"{len(allv)}"
    s0 = float(np.median(allv))
    V["S0"] = bt.sgn(s0, 1)
    V["ONES0"] = bt.sgn(1 + s0, 1)
    # 樹脂温度最高値 − 加熱シリンダ温度
    dts = {m: sq.dt_stats(m) for m in bt.MATS}
    check(all(s[0] < 0 < s[1] for s in dts.values()), "樹脂温度最高値は、加熱シリンダ温度より低い条件も高い条件もある")
    V["DTROWS"] = "、".join(f"{MAT_JA[m]} {bt.sgn(s[0], 0)}〜$+{s[1]:.0f}$ ℃" for m, s in dts.items())
    # 符号の確かめの例（リサイクルPP）
    X = raw["MIX"]
    check(X["SUP"] and X["EV"] > 0, "リサイクルPP は縦の係数が正で、支持されている")
    lo, hi, tref = X["TLO"], X["THI"], X["TREF"]
    a_lo, a_hi = bt.ln_arr(X["EV"], lo, tref), bt.ln_arr(X["EV"], hi, tref)
    check(a_lo > 0 > a_hi, "低い温度で ln a > 0、高い温度で ln a < 0")
    V.update({"XLO": f"{lo}", "XHI": f"{hi}", "ALO": f"{a_lo:+.3f}".replace("-", "$-$"), "AHI": f"{a_hi:+.3f}".replace("-", "$-$"),
              "FLO": f"{math.exp(a_lo):.3f}", "FHI": f"{math.exp(a_hi):.3f}"})
    G = raw["GPPS"]
    check(G["EV"] - G["EH"] > 3, "GPPS の縦と横の係数は、はっきり違う")
    check(all(raw[m]["LIT_DROP"] > 50 for m in bt.MATS), "縦の係数 40 kJ/mol では尤度が大きく下がる")
    check(not raw["PP"]["SUP"] and raw["GPPS"]["SUP"], "PP は支持されず、GPPS は支持される")
    for k in ("EV_PP", "EV_MIX", "EV_GPPS", "EH_GPPS", "EVLO_PP", "EVHI_PP", "VR_MIX", "VRT_MIX", "VR_GPPS", "VRT_GPPS",
              "TREF_PP", "TREF_GPPS", "LIT_PP", "LIT_MIX", "LIT_GPPS", "DLML_PP", "SHL_MIX", "SHH_MIX"):
        V[k] = N[k]
    V["DATE"] = rc.today_ja()
    V["QA"] = bt.STEM_QA.replace("_", r"\_")
    tex = TEMPLATE
    for k, v in V.items():
        tex = tex.replace(f"@@{k}@@", str(v))
    check("@@" not in tex, "資料の @@…@@ をすべて置き換えた")
    return tex, med, dts


TEMPLATE = r"""%% 生成：04_補助スクリプト/build_poster4_arrhenius_note.py（直接は直さない。直すときはスクリプトを直して作り直す）
\documentclass[paper=a4paper,fontsize=11pt,line_length=44zw,number_of_lines=38]{jlreq}
\usepackage[haranoaji]{luatexja-preset}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{array}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{needspace}
\usepackage[hidelinks]{hyperref}
\newcommand{\kak}[1]{\textcolor{orange!75!black}{（要確認：#1）}}
\newcommand{\Kbox}[1]{\par\noindent\colorbox{blue!6}{\parbox{\dimexpr\linewidth-2\fboxsep\relax}{#1}}\par\vspace{0.6ex}}
\setlist[itemize]{leftmargin=1.5\zw,itemsep=0.2ex,topsep=0.4ex}
\begin{document}
\begin{center}
{\Large アレニウスの式 ― 普段の使い方と、このモデルでの使い方}\\[0.6ex]
{\small @@DATE@@　関係する資料：「@@QA@@.pdf」（同じフォルダ。Q の番号は、その資料の番号）}
\end{center}

\Kbox{\textbf{結論}
\begin{itemize}
  \item \textbf{式の形・符号・ずらす位置は、普段の使い方（時間–温度換算）と同じ}です。縦のずれ $\ln a$ は $\ln\eta$ に足し、横のずれ $\ln a$ は $\ln\dot{\gamma}$ に足します。
  \item \textbf{違いは 3 つ}：(1) 温度 $T$ に、樹脂そのものの温度ではなく\textbf{加熱シリンダの設定温度} $T_\mathrm{set}$ を使う。(2) 縦と横に\textbf{別々の係数}（$E_v$・$E_h$）を使う（普段は 1 つ）。(3) 係数 $E$ は物性値（活性化エネルギー）ではなく、\textbf{データから決めた見かけの係数}。
  \item \textbf{正しいか}：予測のための統計モデルとしては正しい使い方です（普段の形を特別な場合として含む一般化で、係数 0 とも比べて決めている）。ただし、$E$ を活性化エネルギーと呼ぶこと、文献値と比べること、学習にない温度へ延ばすことは、正しくない／注意が要ります。
\end{itemize}}

\section*{1. 普段の使い方}
\textbf{(1) もとの式（化学反応の速さ）}
\[ k = A\,\exp\!\Bigl(-\frac{E_a}{RT}\Bigr) \]
$k$ は反応の速さ、$E_a$ は活性化エネルギー（物質ごとの値）、$T$ は\textbf{反応している物質の絶対温度}、$R$ = 8.314 J/(mol·K)、$A$ は定数。温度が高いほど速い。

\textbf{(2) 溶融した樹脂の粘度}：流れる速さ（粘度の逆数）がアレニウス型になると考えるので、粘度は符号が逆になります。
\[ \eta_0(T) = B\,\exp\!\Bigl(\frac{E}{RT}\Bigr) \]
$\eta_0$ はゼロせん断粘度（ゆっくり流したときの粘度）、$E$ は流動の活性化エネルギー（文献の PP で 40 kJ/mol 前後）。温度が高いほど粘度が低い。

\textbf{(3) 温度シフトファクター}：基準温度 $T_\mathrm{ref}$ の粘度との比をとると、定数 $B$ が消えます。
\[ a_T = \frac{\eta_0(T)}{\eta_0(T_\mathrm{ref})}, \qquad \ln a_T = \frac{E}{R}\Bigl(\frac{1}{T} - \frac{1}{T_\mathrm{ref}}\Bigr) \]
$T_\mathrm{ref}$ は計算上の基準で、どこに置いてもよい。$T < T_\mathrm{ref}$ なら $\ln a_T > 0$（粘度が高い側）。

\textbf{(4) 時間–温度換算（マスターカーブ）}：温度が変わると、分子の動きの速さがすべて同じ倍率 $a_T$ で変わる（熱レオロジー的に単純）と考えると、粘度の曲線は、\textbf{縦にも横にも同じ量 $\ln a_T$ だけ}ずれます。
\[ \eta(\dot{\gamma}, T) = a_T\,\eta_\mathrm{ref}(a_T\dot{\gamma}) \quad\Longleftrightarrow\quad
   \ln\eta = \underbrace{\ln a_T}_{\mbox{\scriptsize 縦}} + F\bigl(\ln\dot{\gamma} + \underbrace{\ln a_T}_{\mbox{\scriptsize 横}}\bigr) \]
$F$ は基準温度の曲線（Cross 式などの決まった式）。Cross-WLF 式 $\eta = \eta_0(T)/[1 + (\eta_0(T)\dot{\gamma}/\tau^*)^{1-n}]$ も、$\eta_0(T)$ が縦と横の両方に入るので、この形です（温度の部分が WLF 式）。

\section*{2. このモデルでの使い方}
\[
\ln\eta \;=\; \ln a_v(T_\mathrm{set}) \;+\; f\bigl(\ln\dot{\gamma} + \ln a_h(T_\mathrm{set}),\ \ln\Delta P_2,\ \ln T_\mathrm{ff}\bigr) \;+\; \varepsilon,
\qquad \ln a_{v,h}(T) = \frac{E_{v,h}}{R}\Bigl(\frac{1}{T} - \frac{1}{T_\mathrm{ref}}\Bigr)
\]
PP・リサイクルPP は縦だけ（$E_h = 0$、$a_h = 1$）、GPPS は縦と横。$f$ はガウス過程、$\varepsilon$ はショット間のばらつき。
\par\vspace{1.2ex}
{\small
\begin{center}
\begin{tabular}{>{\raggedright\arraybackslash}p{6.5\zw}>{\raggedright\arraybackslash}p{11\zw}>{\raggedright\arraybackslash}p{13.5\zw}>{\raggedright\arraybackslash}p{9\zw}}
\toprule
項目 & 普段 & このモデル & 正しいか \\
\midrule
式の形 & $\ln a = (E/R)(1/T - 1/T_\mathrm{ref})$ & 同じ & ○ 同じ \\
縦のずれ（位置） & $\ln a_T$ を $\ln\eta$ に足す & $\ln a_v$ を $\ln\eta$ に足す & ○ 位置・符号とも同じ \\
横のずれ（位置） & $\ln a_T$ を $\ln\dot{\gamma}$ に足す（縦と同じ量） & $\ln a_h$ を $\ln\dot{\gamma}$ に足す（縦と別の係数。PP・リサイクルPP は 0） & ○ 普段の形を含む一般化（3 節の (2)） \\
温度 $T$ & 樹脂そのものの温度（測定中は一定） & 加熱シリンダの設定温度 $T_\mathrm{set}$。樹脂の温度（その最高値 $T_\mathrm{ff}$）はガウス過程の入力 & △ 予測の前に分かる値を使うための選択（3 節の (3)） \\
係数 $E$ & 物性値（流動の活性化エネルギー） & データから決めた見かけの係数 & △ 物性値として読まない（3 節の (4)） \\
粘度 $\eta$ & 補正した粘度（等温の測定） & 見かけの粘度（冷却・せん断発熱を含む） & ― 目的に合わせた選択 \\
ずらした後の曲線 & 決まった式（Cross 式など） & ガウス過程 $f$（形を決めずに学習。ほかの入力も持つ） & ○ \\
基準温度 & どこでもよい & 3 水準の真ん中（@@TREF_PP@@ ℃、GPPS @@TREF_GPPS@@ ℃） & ○ 結果にほぼ影響しない（3 節の (6)） \\
\bottomrule
\end{tabular}
\end{center}
}

\textbf{符号と位置の確かめ（リサイクルPP、$E_v$ = @@EV_MIX@@ kJ/mol、$T_\mathrm{ref}$ = @@TREF_PP@@ ℃）}：@@XLO@@ ℃ では $\ln a_v$ = @@ALO@@（粘度を @@FLO@@ 倍）、@@XHI@@ ℃ では @@AHI@@（@@FHI@@ 倍）。低い温度ほど粘度が高い向きで、普段と同じです。@@VRT_MIX@@ の粘度の比は @@VR_MIX@@ 倍。

\textbf{この式は、平均関数として学習の前に決めたのか}：式全体ではありません。
\begin{itemize}
  \item 学習の前に決めたのは、$\ln a$ の\textbf{式の形}（アレニウス型、ずらす向き、基準温度）だけ。係数 $E$ は学習で決める（@@Q_form@@）。
  \item $f$ はガウス過程そのもので、形は決めていない（平均関数は 0、カーネルは Matern 5/2 ＋ 線形 ＋ ノイズ。@@Q_kern@@）。
  \item ガウス過程の言葉で言うと、$\ln\eta$ の平均を「定数（学習データの $\ln\eta$ の平均）＋ $\ln a_v(T_\mathrm{set})$」とした形。\textbf{縦のずれは、係数 $E_v$ を持つ平均関数の一部}とみなせる。\textbf{横のずれは平均関数ではなく、入力の変換}。普段の時間–温度換算でも、縦は曲線の外に足す項、横は曲線の引数の変換で、位置は同じ。
\end{itemize}

\section*{3. それは正しいのか}
\textbf{(1) 位置と符号}：普段と同じ（2 節の表と確かめ）。正しい。

\textbf{(2) 縦と横を別々の係数にしたこと}：普段の形（$E_h = E_v$）は、その特別な場合として含まれます。どちらが合うかは、データの尤度で選んでいます（@@Q_vh@@）。普段の形が合わない理由の目安：
\begin{itemize}
  \item 曲線の傾きを $s = d\ln\eta/d\ln\dot{\gamma}$ とすると、縦と横を同じ $\ln a$ だけずらしたとき、同じせん断速度での粘度の変化は $(1+s)\ln a$。
  \item 普段の粘度は $-1 < s \le 0$（せん断応力は、せん断速度とともに増える）なので、$1+s > 0$ で、低温ほど粘度が高くなる。
  \item この見かけの粘度の曲線は、傾きが $-1$ より急（学習データの、加熱シリンダ温度と厚みの組ごとの傾き：中央値 @@SMED@@。@@NSL@@ 組中 @@NSTEEP@@ 組が $-1$ より急、範囲 @@SRANGE@@）。$s$ = @@S0@@ なら $1+s$ = @@ONES0@@ で、同じ量でずらすと「低温ほど粘度が低い」向きになり、実測と逆（本体の検討でも、同じ量でずらす形は合わなかった）。
  \item 実際に、GPPS の係数は縦 @@EV_GPPS@@、横 @@EH_GPPS@@ kJ/mol で、同じにはならなかった。
  \item ★これは、すべての入力をまとめた見かけの曲線での目安。このモデルの $f$ は樹脂圧力差・樹脂温度最高値も入力に持つので、その中での傾きとは違う\kak{目安の説明}。
\end{itemize}

\textbf{(3) 温度に加熱シリンダの設定温度を使ったこと}：アレニウスの式の $T$ は、本来は\textbf{樹脂そのものの温度}です。キャビティの中の樹脂の温度は、加熱シリンダ温度と違い、流れの中で変わります（学習データの条件の平均で、樹脂温度最高値 − 加熱シリンダ温度は @@DTROWS@@）。
\begin{itemize}
  \item そのため、$E$ は「設定温度を変えたときの粘度の変わり方のうち、樹脂温度最高値・樹脂圧力差の入力で説明されない残り」を表す係数になる\kak{考察}。
  \item 設定温度は成形の前に決まる値なので、予測のモデルとしては筋が通る。樹脂温度最高値でずらす形も比べたが、支持されなかった（@@Q_tff@@）。
\end{itemize}

\textbf{(4) $E$ の大きさ}：縦の係数は PP @@EV_PP@@（95\% 区間 @@EVLO_PP@@〜@@EVHI_PP@@。支持されない）、リサイクルPP @@EV_MIX@@、GPPS @@EV_GPPS@@ kJ/mol で、文献の流動の活性化エネルギー（PP で 40 kJ/mol 前後）よりずっと小さい値です。縦の係数を 40 kJ/mol にすると、尤度は最大から PP @@LIT_PP@@、リサイクルPP @@LIT_MIX@@、GPPS @@LIT_GPPS@@ 下がり、データとまったく合いません。(3) の理由と、見かけの粘度に冷却やせん断発熱が入っていることから、$E$ は\textbf{このモデルの中の「見かけのシフトの係数」}で、活性化エネルギーとは呼べません（@@Q_e3@@）。

\textbf{(5) 学習にない温度}：加熱シリンダ温度は 3 水準だけなので、その間はアレニウス型でも WLF 型でもほぼ同じ曲線になります（型は尤度で選んだ。@@Q_wlf@@）。3 水準の外（例えば 250 ℃）の予測は、式の形をそのまま延ばした値で、その不確かさは予測幅に入りません。

\textbf{(6) 基準温度 $T_\mathrm{ref}$ を 3 水準の真ん中にしたこと}：
\begin{itemize}
  \item $T_\mathrm{ref}$ は計算上の基準で、変えても $E$ と予測はほぼ変わらない。$T_\mathrm{ref}$ を変えると、$\ln a$ はすべてのデータで同じ定数だけずれ、モデルの定数の部分（$\ln\eta$ の平均と、線形カーネルの定数項）が吸収するため\kak{計算では確かめていない。厳密には、線形カーネルの定数項の事前の置き方の分だけ、わずかに変わりうる}。
  \item 真ん中にした利点：基準温度のデータは動かないので、ずらした後の曲線（マスターカーブ）が実際に測った温度の曲線になり、読みやすい。両端の温度のずれが、ほぼ同じ大きさで逆向きになる（リサイクルPP：@@XLO@@ ℃ のデータを約 @@SHL_MIX@@\% 小さく、@@XHI@@ ℃ を約 @@SHH_MIX@@\% 大きく）。$E$ のずれが、データの真ん中で 0、両端でも小さい影響になり、$E$ と定数の役目が分かれやすい（回帰で入力を中心化するのと同じ\kak{考察}）。
  \item \kak{210 ℃ に決めた当時の理由（研究の初めの決定）は、ご自身の言葉で}
\end{itemize}

\section*{4. 聞かれたときの一言}
\Kbox{アレニウスの式の形と、ずらす位置は、普段の時間–温度換算と同じです。違いは、温度に加熱シリンダの設定温度を使い、縦と横を別々の係数にして、係数をこのデータから決めた点です。そのため、係数 $E$ は活性化エネルギーではなく、このモデルの中での見かけのシフトの係数です。}

{\small
\textbf{関係する質問対策}：@@Q_wlf@@（アレニウスの式とは）、@@Q_ewhat@@（係数 $E$ とは）、@@Q_vh@@（縦と横）、@@Q_mc@@（マスターカーブ）、@@Q_e3@@（係数の値）、@@Q_tset@@（加熱シリンダ温度は入力か）、@@Q_form@@（式は学習の前に定義したか）。

\textbf{数値の出どころ}：係数・倍率・尤度の差は「@@QA@@.pdf」と同じ（バージンPP は、樹脂圧力差を直して学習し直した 4回目）。見かけの曲線の傾きと、樹脂温度最高値 − 加熱シリンダ温度は、各材料の学習データ（5data）の成形条件ごとの平均から計算した。
}
\end{document}
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=bt.OUT_DEFAULT, help="tex と PDF を置くフォルダ（リポジトリ直下から）")
    a = ap.parse_args()
    out = os.path.join(rc.W, a.out)
    for e in ("tex", "pdf"):
        p = os.path.join(out, f"{STEM}.{e}")
        if os.path.exists(p):
            sys.exit(f"すでにある：{p}（上書きしない。前のファイルを _to_delete/ へ移すか、--out で別のフォルダを指定）")
    N, raw = bt.load()
    tex, med, dts = build(N, raw)
    work = os.path.join(rc.W, "_tmp", "poster4_arrhenius", datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(work, exist_ok=False)
    tex_p, pdf_p, missing, over = bt.compile_tex(tex, STEM, work)
    os.makedirs(out, exist_ok=True)
    for src in (tex_p, pdf_p):
        dst = os.path.join(out, os.path.basename(src))
        if os.path.exists(dst):
            sys.exit(f"すでにある：{dst}")
        shutil.copy2(src, dst)
    print(f"{os.path.basename(pdf_p)}：フォントにない文字 {missing}、はみ出し（Overfull）{over}")
    print("見かけの流動曲線の傾き（中央値）：" + "、".join(f"{m} {v:.2f}" for m, v in med.items()))
    print("作業フォルダ:", os.path.relpath(work, rc.W))
    print("保存:", a.out)


if __name__ == "__main__":
    main()
