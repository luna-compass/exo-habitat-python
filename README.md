# EXO HABITAT LAB — Python/Streamlit版

系外惑星の生命可能性を判定するツール。JS版 exo-habitat-lab.html のPython移植版です。

## ファイル構成

| ファイル | 役割 |
|---|---|
| `exo_core.py` | 計算エンジン(Kopparapu HZ / ESI / 総合スコア / 実在惑星カタログ13件) |
| `app.py` | Streamlit UI(スライダー・軌道図・ランキング表) |

## 起動方法

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 科学的根拠

- ハビタブルゾーン: Kopparapu et al. (2013)
- ESI(地球類似性指数): Schulze-Makuch et al. (2011)
- 平衡温度: アルベド0.3を仮定
- 総合スコアは本ツール独自の目安

## コアだけ使う

```python
import exo_core as core
r = core.evaluate(teff=2600, L=0.000553, a=0.0293, R=0.92, M=0.69)  # TRAPPIST-1e
print(r.total, r.verdict, r.esi_val)
```

Streamlit Cloud にデプロイすれば、Luna-compass と同じようにWeb公開できます。
