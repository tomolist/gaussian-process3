# -*- coding: utf-8 -*-
"""材料別の温度シフト GPR のノート（01_機械学習コードフォルダ/材料別_温度シフトファクター検討/ の下の 6 つ。2026-11-06 に④Tff の入力の有無の比較を足した）の説明書を作る。

使い方（リポジトリ直下から）: uv run python 04_補助スクリプト/build_mat_nb_manual.py
report_mat_nb_manual_template.tex の @@項目@@ に、mat_common の設定（学習ファイルの列、元ファイル名の形式、結果のフォルダの名前、材料）と、
05 フォルダの今のデータの概要を入れて、01_機械学習コードフォルダ/材料別_温度シフトファクター検討/説明書_材料別温度シフトGPRのノート.tex を書き、
そのフォルダで LuaLaTeX を 2 回動かす（補助ファイルは _tmp/report_mat_nb_manual/ に出す）。学習の結果は使わないので、ノートを実行していなくても作れる。
2026-10-28（ユーザー依頼）：このフォルダを初めて開いた人向けに、ノートの目的・調べること・使えるデータ・使い方を 1 冊にまとめた。
列・フォルダの名前・材料をコードから取るので、mat_common.py を直したときは、これを実行し直す。
2026-11-02：シフトファクターの型を材料ごとに分けなくなった（ユーザー決定）ので、材料の表は基準温度と WLF 型の Tg だけにし、モデルのフォルダの表は型の付いた記号と C にした。
2026-11-03：LuaLaTeX の作業フォルダを、実行ごとに _tmp/report_mat_nb_manual/<日時>/ に新しく作る形にした（_tmp/ のファイルは消さず、上書きもしない決まりのため）。
説明書の tex と PDF は上書きするので、作り直す前に、前の版を _to_delete/ へ移しておく。
2026-12-11（ユーザー依頼）：②の MCMC 版（build_mat_shift_mcmc_nb.py。02_MCMC(適応型RWM)/）を足した（6.5 節、表 tab:mcmcdiff・tab:mcmcset、ノートの関係の図、FAQ、用語集）。
あわせて、2026-11-16 のユーザーのフォルダの整理（①③④は 01_材料別_温度シフトファクター検討用コード/、②は 02_材料別_温度シフト機械学習コード/01_勾配法（L-BFGS-B）/）に、ノートの場所を合わせた
（それまでの場所のままでは、下の NB の assert で止まった）。温度ホールドアウト検証のノート（03_材料別_温度ホールドアウト検証用コード/）は、この説明書には、まだ載せていない。
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import time

import report_common as rc

os.environ["NB_REPO"] = rc.W                         # mat_common が 05 フォルダを探す場所（リポジトリ直下）
import mat_common as mc

NB_ROOT = os.path.join(rc.W, "01_機械学習コードフォルダ", "材料別_温度シフトファクター検討")
DIR_TRAIN = "02_材料別_温度シフト機械学習コード/01_勾配法（L-BFGS-B）"       # ②（2026-11-16 のユーザーのフォルダの整理で、この場所になった）
DIR_TRAIN_MCMC = "02_材料別_温度シフト機械学習コード/02_MCMC(適応型RWM)"     # ②の MCMC 版（2026-11-18）
DIR_STUDY = "01_材料別_温度シフトファクター検討用コード"                      # ①③④（同上）
NB = {"TRAIN": (DIR_TRAIN, "材料別_温度シフトGPR_ARD対応Matern52＋線形＋ホワイトノイズ.ipynb"),
      "TRAIN_MCMC": (DIR_TRAIN_MCMC, "材料別_温度シフトGPR_MCMC_ARD対応Matern52＋線形＋ホワイトノイズ.ipynb"),     # build_mat_shift_mcmc_nb.py
      "STUDY": (DIR_STUDY, "材料別_温度シフトファクターの検討_ARD対応Matern52＋線形＋ホワイトノイズ.ipynb"),
      "THICK": (DIR_STUDY, "材料別_厚みごとの比較_温度シフトファクターの検討_ARD対応Matern52＋線形＋ホワイトノイズ.ipynb"),   # 名前は 2026-11-05 にユーザーが変えたもの
      "TFF": (DIR_STUDY, "材料別_Tffの入力の有無の比較_ARD対応Matern52＋線形＋ホワイトノイズ.ipynb")}   # ④（2026-11-06。build_mat_tff_input_nb.py）
TFF_DIR = "Tffの入力の有無の比較"       # ④の結果のフォルダ（<版>/全厚み総合/ の下。build_mat_tff_input_nb.py の OUT_NAME と同じ）
TIME_TFF = "約 3 分"                    # ④の時間の目安（2026-11-06 の確かめの実行で計測。3 材料・全ショット版）
TIME_MCMC = "約 32 分"                  # ②の MCMC 版の時間の目安（2026-12-01 の本番の実行で計測。3 材料の全厚み・全ショット版。16:11〜16:43）
STEM = "説明書_材料別温度シフトGPRのノート"
COL_INFO = {      # 学習ファイルの列（mat_common.COLS の記号）→ (説明, 単位)
    "file": ("1 ショットの計測ファイルの名前（形式は 4.4 節）", "―"),
    "H": ("キャビティ厚み $H$（モデルの入力には使わない。条件の区別・外れ値の検知・厚みごとの比較に使う）", "mm"),
    "v": ("射出速度（条件の区別、検証の低速側・高速側の分け方に使う）", "mm/s"),
    "eta": ("見かけの樹脂粘度 $\\eta$（\\textbf{目的変数}）", "Pa·s"),
    "gd": ("見かけのせん断速度 $\\gd$（説明変数）", "1/s"),
    "P31": ("流動中樹脂圧力 P3\\_1（モデルには使わない。P3\\_3 との相関を見るだけ）", "MPa"),
    "P32": ("流動中樹脂圧力 P3\\_2（同上）", "MPa"),
    "P33": ("流動中樹脂圧力 \\PIII（説明変数）", "MPa"),
    "Tset": ("加熱シリンダ温度 $\\Tset$（説明変数）。2 通りの書き方のどちらか。列がなければ元ファイル名から取る", "℃"),
    "Tff": ("流動中樹脂温度 $\\Tff$（説明変数。型内樹脂温度）", "℃"),
}
V = {}


def esc(s):
    return str(s).replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("%", "\\%").replace("&", "\\&").replace("#", "\\#")


for key, (folder, name) in NB.items():                 # ノートの場所が変わったら、ここで気づく
    assert os.path.isfile(os.path.join(NB_ROOT, folder, name)), f"ノートが見つからない：{folder}/{name}"
    V[f"NB_{key}"] = name
V["DIR_TRAIN"], V["DIR_TRAIN_MCMC"], V["DIR_STUDY"] = DIR_TRAIN, DIR_TRAIN_MCMC, DIR_STUDY
V["TFF_DIR"], V["TIME_TFF"], V["TIME_MCMC"] = TFF_DIR, TIME_TFF, TIME_MCMC

# ---- 学習ファイルの列（mat_common.COLS・REQUIRED から）
assert set(mc.COLS.values()) == set(COL_INFO), f"mat_common.COLS の列と、この説明の列が違う：{set(mc.COLS.values()) ^ set(COL_INFO)}"
rows = []
for col, sym in mc.COLS.items():
    need = "必須" if sym in mc.REQUIRED else ("どちらか（なくても可）" if sym == "Tset" else "任意")
    rows.append(f"\\file{{{col}}} & {need} & {COL_INFO[sym][1]} & {COL_INFO[sym][0]} \\\\")
V["TABLE_COLS"] = "\n".join(rows)
V["RE_SRC"] = mc.RE_SRC

# ---- 材料（mat_common.MAT_NAMES・MAT_FOLDERS・DEFAULT_SHIFT_CFG から）
rows = []
for mat, name in mc.MAT_NAMES.items():
    cfg = mc.DEFAULT_SHIFT_CFG[mat]
    rows.append(f"\\file{{{mat}}} & {esc(name)} & \\file{{{mc.MAT_FOLDERS[mat]}}} & {cfg['Tref']:g} ℃ & ${cfg['Tg']:g}$ ℃ \\\\")
V["TABLE_MATS"] = "\n".join(rows)

# ---- モデルのフォルダの名前（mat_common.MODEL_DIRS・MODEL_JA から）
V["TABLE_MODEL_DIRS"] = "\n".join(f"{esc(k)} & \\file{{{d}}} & {esc(mc.MODEL_JA[k].split('（', 1)[1].rstrip('）'))} \\\\" for k, d in mc.MODEL_DIRS.items()
                                  if mc.key_form(k) or k == "C")     # 型の付いた記号と C（型の付かない記号は、10-26 までの結果のためだけに残してある）
V["V_SHOT"], V["V_COND"] = mc.VERSION_DIRS["shot"], mc.VERSION_DIRS["cond"]
V["THICK_TOTAL"], V["THICK_EACH"], V["STUDY_DIR"] = mc.THICK_TOTAL, mc.THICK_EACH, mc.STUDY_DIR
for k in ["B_Tset_Arr", "B_Tset_WLF", "B_Tff_Arr", "B_Tff_WLF", "C"]:
    V[f"DIR_{k.upper()}"] = mc.MODEL_DIRS[k]

# ---- 05 フォルダの今のデータ（問題データ一覧の「除外」を除いた後）
def pick_csv(mat, grp):
    """材料フォルダの中の CSV（温度適切版を除く）。PP のように 2 つあるとき（元のファイルと、ユーザーが P3_3 を直した「1117修正_」付き。2026-11-17）は、修正後を使う。
    この表の項目（行数・条件数・ショット・設定温度・厚み・射出速度）は、どちらを読んでも同じ（直したのは厚み 0.5 mm の P3_3 だけ）"""
    fs = [f for f in sorted(glob.glob(os.path.join(mc.DATA_ROOT, mc.MAT_FOLDERS[mat], mc.DATA_SUB, mc.GROUP_DIRS[grp], "*.csv")))
          if "温度適切" not in os.path.basename(os.path.dirname(f))]
    if len(fs) > 1:
        fs = [f for f in fs if os.path.basename(f).startswith("1117修正_")]
    assert len(fs) == 1, f"{mat}・{grp}：使う CSV が 1 つに決まらない：{fs}"
    return fs[0]


for _mat in mc.MAT_NAMES:
    for _grp in ("5data", "3data"):
        mc.SOURCES.setdefault(_mat, {})[_grp] = pick_csv(_mat, _grp)
mc.load_all(list(mc.MAT_NAMES))
rows = []
for (mat, grp), f in mc.FILE_INFO.items():
    rows.append(f"{esc(f['材料'])} & {'学習（5data）' if grp == '5data' else '検証（3data）'} & {f['使う行数']}（{f['条件数']}） & {f['ショット/条件']} & "
                f"{f['設定温度']} & {f['厚み']} & {f['射出速度']} \\\\")
V["TABLE_DATA"] = "\n".join(rows)

# ---- 原稿を書いて、LuaLaTeX を 2 回
tex = open(os.path.join(rc.HERE, "report_mat_nb_manual_template.tex"), encoding="utf-8").read()
V = {"DATE": rc.today_ja(), **V}
for key, val in V.items():
    tex = tex.replace(f"@@{key}@@", str(val))
left = sorted(set(re.findall(r"@@([A-Za-z0-9_]+)@@", tex)))
assert not left, f"置き換えていない項目: {left}"
with open(os.path.join(NB_ROOT, f"{STEM}.tex"), "w", encoding="utf-8", newline="\n") as f:
    f.write(tex)
out = os.path.join(rc.W, "_tmp", "report_mat_nb_manual", time.strftime("%Y%m%d_%H%M%S"))   # 実行ごとに新しいフォルダ（前の補助ファイルを消さず、上書きもしない。2026-11-03）
os.makedirs(out, exist_ok=True)
for i in range(3):                                     # 2 回では、目次・参照のページ番号が最後までずれることがあるので、3 回（2026-12-11）
    r = subprocess.run([rc.LUALATEX, "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={out}", f"{STEM}.tex"], cwd=NB_ROOT, capture_output=True)
    if r.returncode != 0:
        print(r.stdout.decode("utf-8", "replace")[-3000:])
        sys.exit(f"lualatex が失敗しました（{i + 1} 回目）")
shutil.copy2(os.path.join(out, f"{STEM}.pdf"), os.path.join(NB_ROOT, f"{STEM}.pdf"))
print("作成:", os.path.join(NB_ROOT, f"{STEM}.pdf"), "と .tex")
