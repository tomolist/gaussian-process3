# -*- coding: utf-8 -*-
"""学習用ノートのセル14（パリティ図）・セル16（学習結果グラフ）の図の設定が、表（mat_fig_settings.py）と合っているかを確かめる（2026-12-11 のユーザー依頼）。

ユーザーは、勾配法版のノート（共通・PP_・MIXPP_・GPPS_）のこの 2 つのセルの設定を手で直す。MCMC 版の 5 つのノートと、勾配法版の解説付きのノートは、
その手の直しを写した表（mat_fig_settings.py の FIG_VALID・FIG_FLOW）から作る。ユーザーがまた設定を直したら、表を直して、それらを作り直す必要がある。
このスクリプトは、ノートのセル14・16 を、「生成スクリプトの素の出力に表を入れたセル」と比べて、違う行を示す。

使い方（リポジトリ直下で）: uv run python 04_補助スクリプト/check_mat_fig_settings.py [ノート ...]
  ノートを書かなければ、勾配法版（01_勾配法（L-BFGS-B）/）と MCMC 版（02_MCMC(適応型RWM)/）のノートすべて。終了コードは、違いがあれば 1。
  勾配法版のユーザーのノートに違いが出たとき＝ユーザーが設定をまた直した → mat_fig_settings.py の表と、解説ファイル（mat_shift_nb_解説/code18.txt・code20.txt）を直して、
  MCMC 版（build_mat_shift_mcmc_nb.py）と、勾配法版の解説付き（build_mat_shift_nb_commented.py 学習）を作り直す（古いものは git rm）。
  （比べるのは、コメントの前の空白と解説の行〔# ▶〕を除いた、セルの中身。セルを実行して出た出力は見ない）
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

from mat_fig_settings import HEAD_FLOW, HEAD_VALID, apply_fig_settings

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
NB_DIR = os.path.join(REPO, "01_機械学習コードフォルダ", "材料別_温度シフトファクター検討", "02_材料別_温度シフト機械学習コード")
HEADS = (HEAD_VALID, HEAD_FLOW)


def norm(text):
    """コメントの前の空白と、解説の行（# ▶）を除いた行のリスト"""
    return [re.sub(r"\s+#", " #", ln) for ln in text.split("\n") if not re.match(r"^\s*# ▶ ", ln)]


def pick(nb):
    out = {}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            s = "".join(c["source"])
            for h in HEADS:
                if s.startswith(h):
                    out[h] = s
    return out


def expected():
    work = os.path.join(REPO, "_tmp", "check_mat_fig_settings", time.strftime("%Y%m%d_%H%M%S") + f"_{os.getpid()}")
    os.makedirs(work, exist_ok=False)
    base = os.path.join(work, "base.ipynb")
    r = subprocess.run([sys.executable, os.path.join(HERE, "build_mat_shift_nb.py"), base], capture_output=True)
    if r.returncode != 0 or not os.path.exists(base):
        sys.exit(f"生成スクリプトの素の出力を作れなかった：{r.stderr.decode('utf-8', 'replace')}")
    nb = json.load(open(base, encoding="utf-8"))
    apply_fig_settings(nb["cells"])
    return pick(nb)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    paths = sys.argv[1:] or sorted(glob.glob(os.path.join(NB_DIR, "01_勾配法（L-BFGS-B）", "*.ipynb")) + glob.glob(os.path.join(NB_DIR, "02_MCMC(適応型RWM)", "*.ipynb")))
    exp = expected()
    assert set(exp) == set(HEADS), list(exp)
    bad = 0
    for p in paths:
        got = pick(json.load(open(p, encoding="utf-8")))
        label = os.path.relpath(p, NB_DIR)
        for h in HEADS:
            tag = h.split("：")[0].replace("# ", "")
            if h not in got:
                print(f"× {label} の {tag}：セルがない")
                bad += 1
                continue
            a, b = norm(exp[h]), norm(got[h])
            if a == b:
                print(f"○ {label} の {tag}：表と一致（{len(a)} 行）")
                continue
            bad += 1
            diff = [(x, y) for x, y in zip(a, b) if x != y]
            print(f"× {label} の {tag}：表と違う（行数 表 {len(a)}・ノート {len(b)}、違う行 {len(diff)}）")
            for x, y in diff[:20]:
                print(f"     表    ：{x[:110]}\n     ノート：{y[:110]}")
    print("すべて表と一致" if not bad else f"表と違う所が {bad} 個ある。ユーザーが勾配法版の設定をまた直したときは、mat_fig_settings.py の表と解説ファイルを直して、MCMC 版・解説付きを作り直す")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
