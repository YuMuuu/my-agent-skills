---
name: ableton-live
description: AbletonOSC で起動中の Ableton Live を操作する。Live セットの状態確認、再生やテンポの変更、MIDI クリップへの打ち込み、プラグインや Max for Live デバイスのパラメーター操作に使う。
---

# Ableton Live

通常版の Live で AbletonOSC を優先する。画面の見た目を確認するときや、OSC に操作手段がないときは Computer Use を使う。
セットやプラグインの状態を尋ねられたら、読み取りだけで答える。

## 接続と対象の確認

このスキルのディレクトリを基準に [scripts/live.py](scripts/live.py) を実行する。
引数は JSON 配列で渡す。応答の `args` には、対象の番号が値の前に付くことがある。

```sh
python3 -B scripts/live.py get /live/test
python3 -B scripts/live.py get /live/song/get/track_names
python3 -B scripts/live.py get /live/track/get/devices/name '[0]'
```

- 接続テストの応答は `["ok"]`。送信先は `127.0.0.1:11000`、応答先は `127.0.0.1:11001`。応答ポートを共有するため、コマンドは順に実行する。
- トラック、スロット、デバイス、パラメーターの番号は 0 から始まる。画面の 1 番目は `0`。デバイス一覧の `[0]` は先頭トラックにデバイスがないことを示す。
- 名前と現在の並びから操作対象を特定する。追加や削除の後は一覧を取り直す。同名の候補が複数あり、対象を絞れない場合は変更前に確認する。

## 変更と検証

依頼された変更だけを `send` で送る。送信できても Live が反映したとは限らない。変更後は `get` で結果を確かめる。
応答が途切れたら現在の状態を読み直す。クリップ作成やノート追加をそのまま再送すると、同じ内容を二重に追加しかねない。

### テンポと再生

```sh
python3 -B scripts/live.py get /live/song/get/tempo
python3 -B scripts/live.py send /live/song/set/tempo '[128.0]'
python3 -B scripts/live.py get /live/song/get/tempo
```

再生には `/live/song/start_playing` を使う。停止には `/live/song/stop_playing` を使う。
再生状態は `/live/song/get/is_playing` で確認する。検証のために無断で再生や録音を始めない。

### MIDI クリップ

セッションビューの先頭トラック、先頭スロットを例にする。クリップへの書き込みとリアルタイムの演奏入力を区別する。

1. `/live/track/get/has_midi_input` に `[0]`、`/live/clip_slot/get/has_clip` に `[0,0]` を渡して対象を確認する。
2. 空きスロットに 4 拍のクリップを作る場合は `/live/clip_slot/create_clip` に `[0,0,4.0]` を送る。既存クリップは保持する。
3. `/live/clip/get/is_midi_clip` と `/live/clip/get/notes` に `[0,0]` を渡して種類と内容を確認する。
4. `/live/clip/add/notes` に `[0,0,60,0.0,1.0,100,false]` を送ると、先頭に 1 拍のノートを追加できる。トラックとスロットの後に、音高、開始拍、長さ（拍）、ベロシティ、ミュートの 5 項目を音符ごとに並べる。
5. `/live/clip/get/notes` で既存の音符と追加分を照合する。

### プラグインとデバイス

まず Live に公開されたパラメーターを調べる。
`/live/device/get/parameters/name` に `[トラック番号,デバイス番号]` を渡す。
末尾を `min`、`max`、`is_quantized`、`value` に替えると同じ順序で範囲や現在値を取得できる。
先頭の 2 項目はトラック番号とデバイス番号なので、除いてからパラメーター番号を数える。

`/live/device/set/parameter/value` に `[トラック番号,デバイス番号,パラメーター番号,値]` を送る。
同じ 3 つの番号で `/live/device/get/parameter/value` と `/live/device/get/parameter/value_string` を照合する。
表示上の割合や周波数を内部値と混同しない。目的の項目が一覧にない場合は、Live の Configure で公開できるか確認する。

## 接続できない場合

- AbletonOSC 付属の `pythonosc` を使う。標準の配置先は `~/Music/Ableton/User Library/Remote Scripts/AbletonOSC`。別の場所にある場合は環境変数 `ABLETONOSC_DIR` に AbletonOSC のパスを指定する。
- 応答がなければ、Live の環境設定で「Tempo & MIDI」のコントロールサーフェスに AbletonOSC があるか確認する。ポートの競合時は、ほかのクライアントを勝手に終了しない。
- ほかの操作や引数は、導入した版の `README.md` または [AbletonOSC の API 一覧](https://github.com/ideoforms/AbletonOSC#usage)で確認する。
