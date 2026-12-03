# 第1章 環境構築 — 動くまでが仕事

> **この章のゴール**: 自分のWindows PCに、再現可能なPython分析環境を作り、
> 付属データでグラフを1枚描く(Lv0達成)。

環境構築は地味ですが、実務では「環境が原因で動かない」が日常的に起きます。
ここで**「自分の環境は自分で直せる」**という状態を作っておくと、後の全章が楽になります。

なお、この章は書いてあるとおりに進めば30分で終わることもあれば、
環境との相性で数時間かかることもあります。**エラーが出るのが正常です。**
エラーメッセージを読んで対処する練習だと思ってください。

---

## 1.1 Pythonのインストール

1. https://www.python.org/downloads/ から最新の安定版(3.12系以降)をダウンロード
2. インストーラー起動時、**必ず一番下の「Add python.exe to PATH」にチェック**を入れる
   (これを忘れると後で`python`コマンドが見つからず苦しみます。忘れたら再インストールが早いです)
3. 「Install Now」でインストール

**確認**: PowerShellを開いて(スタートメニューで「powershell」と検索):

```powershell
python --version
```

`Python 3.12.x` のように表示されれば成功です。

> **つまずきポイント: 「python は認識されていません」と出る**
> PATHチェックを忘れた可能性が高いです。インストーラーをもう一度実行し、
> 「Modify」→「Next」→「Add Python to environment variables」にチェック。
> それでも駄目なら、PowerShellを一度閉じて開き直してください(PATHは起動時に読まれます)。

> **つまずきポイント: `python`と打つとMicrosoft Storeが開く**
> Windowsの「アプリ実行エイリアス」が邪魔をしています。
> 設定 → アプリ → アプリの詳細設定 → アプリ実行エイリアス で
> 「python.exe」「python3.exe」を**オフ**にしてください。

---

## 1.2 プロジェクトフォルダと仮想環境(venv)

**仮想環境**とは、プロジェクトごとに独立したPython環境のことです。
「プロジェクトAではpandasの新しい版、Bでは古い版」が共存できます。
実務では**venvを使わない選択肢はない**と思ってください。チームで環境を揃える基盤です。

このパッケージ(`ds-textbook`フォルダ)を、たとえば `C:\Users\<あなた>\projects\` に置いたとして:

```powershell
cd C:\Users\<あなた>\projects\ds-textbook
python -m venv .venv
.venv\Scripts\Activate.ps1
```

成功すると、プロンプトの先頭に `(.venv)` と表示されます。
**この`(.venv)`が出ている状態でだけ、この環境が使われます。**
PowerShellを開き直したら、毎回 `Activate.ps1` を実行してください。

> **つまずきポイント: 「このシステムではスクリプトの実行が無効になっているため…」**
> Windowsで最頻出のエラーです。PowerShellのセキュリティ設定が原因。以下を実行:
>
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```
>
> 「Y」で確定後、もう一度 `Activate.ps1` を実行すれば通ります。
> これは「自分で作ったスクリプトの実行を許可する」設定で、標準的な対処です。

---

## 1.3 ライブラリのインストール

`(.venv)` が付いた状態で:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` には、この教科書で使う全ライブラリ(pandas, numpy, matplotlib,
seaborn, scipy, scikit-learn, jupyterlab, pyarrow)が書いてあります。
数分かかります。**「requirements.txtで環境を配る」のが実務の標準**なので、この形に慣れてください。

**確認**:

```powershell
python -c "import pandas as pd; print(pd.__version__)"
```

バージョン番号が出れば成功です。

---

## 1.4 VS Code と Jupyter

エディタは **Visual Studio Code** を使います(https://code.visualstudio.com/)。
インストール後、拡張機能(左のブロックアイコン)から以下を入れてください:

- **Python**(Microsoft製)
- **Jupyter**(Microsoft製)
- **Japanese Language Pack**(お好みで)

VS Codeで `ds-textbook` フォルダを開き(ファイル → フォルダーを開く)、
右下のインタープリター選択で **`.venv` のPython** を選びます
(`Ctrl+Shift+P` →「Python: Select Interpreter」でも可)。

新しいファイル `check.ipynb` を作ると、Jupyterノートブックとして開きます。
ノートブックは「コードを1かたまり(セル)ずつ実行して結果をすぐ見る」道具で、
**探索的な分析はノートブック、確定した処理は`.py`スクリプト**という使い分けが実務の型です。

---

## 1.5 動作確認 — 最初のグラフ

`check.ipynb` の最初のセルに以下を貼り、`Shift+Enter` で実行:

```python
import pandas as pd
import matplotlib.pyplot as plt

# 日本語フォント設定(Windowsなら Meiryo が確実)
plt.rcParams["font.family"] = "Meiryo"

df = pd.read_csv("data/stores.csv")
print(df)

df.plot.bar(x="store_name", y="floor_area_sqm", legend=False)
plt.title("店舗別売場面積")
plt.ylabel("㎡")
plt.tight_layout()
plt.show()
```

5店舗の棒グラフが、**日本語の文字化けなしで**表示されれば、この章は合格です。

> **つまずきポイント: グラフの日本語が「□□□」(豆腐)になる**
> フォント設定が効いていません。`plt.rcParams["font.family"] = "Meiryo"` を
> **グラフを描く前に**実行しているか確認。Macの人は `"Hiragino Sans"`、
> Linuxの人は `japanize-matplotlib` パッケージを使うのが手軽です。
> この設定は全章で必要なので、**ノートブックの先頭に毎回書く**癖をつけてください。

> **つまずきポイント: `FileNotFoundError: data/stores.csv`**
> ノートブックの「現在地」が `ds-textbook` フォルダになっていません。
> VS Codeで開いているフォルダを確認するか、`import os; print(os.getcwd())` で
> 現在地を表示して、`pd.read_csv("../data/stores.csv")` のように相対パスを調整してください。
> **パスのエラーはこの先100回出会います。**現在地(カレントディレクトリ)の概念だけは
> ここで理解しておくと、100回分の時間を節約できます。

---

## 1.6 現場ではこうする

- **環境をREADMEに書く。** 「Python 3.12 / requirements.txt / venv」の3点が書いてあれば、他人(3ヶ月後の自分を含む)が再現できます。
- **`pip freeze > requirements.txt`** で今の環境を書き出せます。ライブラリを追加したら更新する習慣を。
- **Anacondaについて**: 大学の授業などで使われますが、この教科書は「素のPython + venv + pip」で進めます。企業の開発現場ではこちらが主流であり、仕組みの理解にも近道だからです。conda環境の人は読み替えてもらって構いません。

## 章末演習

1. `python -m venv` で作った `.venv` フォルダを削除し、もう一度環境を作り直して1.5のグラフを再表示してください(**環境は壊しても作り直せる**、を体で覚える演習です)。
2. `pip list` を実行し、インストールされたライブラリの一覧を眺めてください。`pandas` と `scikit-learn` のバージョンをメモしておくこと。
3. `data/data_dictionary.md` を読み、5つのCSVの関係(どの列で繋がるか)を紙に図で描いてください。第2章以降、この図が頭に入っているかで速度が変わります。

**解答の方針**: 1と2は手順どおりであれば正解。3は data_dictionary.md 末尾のリレーション図と一致していればOKです。

---

**次章予告**: いよいよ20万行のPOSデータをpandasで開きます。エクセルでは戦えない規模です。
