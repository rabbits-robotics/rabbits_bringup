# rabbits_bringup

[![CI](https://github.com/rabbits-robotics/rabbits_bringup/actions/workflows/ci.yml/badge.svg)](https://github.com/rabbits-robotics/rabbits_bringup/actions/workflows/ci.yml)

機体を動かすための横断 launch と、機体ごとのコミット固定版 `.repos`。

## 構成

| ファイル | 内容 |
|---|---|
| `launch/gamma.launch.py` | 実機。robot_bridge と操作ノードを起動する。`rviz:=true` で rabbits_gui の表示一式も起動する |
| `launch/gamma_sim.launch.py` | 実機なし。偽ファーム（rabbits_sim）、robot_bridge、rabbits_gui の表示一式、操作ノードを起動する |
| `launch/gamma_replay.launch.py` | 記録した bag の見直し。再生用 bag を作り（rabbits_gui の `replay_bake`）、プレーヤーと、rabbits_gui の再生の表示一式を起動する。再生用 bag には、床の上の位置と向き（オドメトリ）も足す。車輪径などの定数は rabbits_sim の gamma の設定から、関節名は rabbits_gui の gamma の設定から渡す |
| `gamma.repos` | gamma を動かすのに必要なパッケージを、実機で動いたコミットで固定したもの |

## 使い方

```bash
# 偽ファームで
ros2 launch rabbits_bringup gamma_sim.launch.py                          # ゲームパッド + rviz
ros2 launch rabbits_bringup gamma_sim.launch.py input:=game_client
ros2 launch rabbits_bringup gamma_sim.launch.py rviz:=false input:=none   # 配管だけ

# 実機で
ros2 launch rabbits_bringup gamma.launch.py device:=/dev/ttyUSB0
ros2 launch rabbits_bringup gamma.launch.py device:=/dev/serial/by-id/<変換基板の名前> input:=game_client

# 記録した bag を見直す（再生の操作は rviz の再生パネルから）
ros2 launch rabbits_bringup gamma_replay.launch.py bag:=<bag のフォルダ>
```

| 引数 | 既定 | 意味 |
|---|---|---|
| `input` | `gamepad` | `gamepad` / `game_client` / `none` |
| `rviz` | sim: `true`、実機: `false` | rviz2 を起動する |
| `link_path`（sim） | `/tmp/gamma_fake` | 偽ファームの擬似端末へのリンク。bridge の `device` に渡す |
| `device`（実機） | `/dev/ttyUSB0` | ファームウェアのシリアル |
| `game_device`（実機） | `/dev/ttyAMA0` | トランシーバーモジュールの UART。`input:=game_client` のときだけ使う |
| `gamepad` | `dualshock4` | 軸とボタンの番号の組。rabbits_interface の `config/gamepad/<名前>.yaml` |
| `max_omni_vel` / `max_omni_rot_vel` | `0.4` m/s / `1.0` rad/s | 走りの並進と旋回の速度。歩きはこの `walk_scale` 倍 |
| `bag`（replay） | （必須） | 記録した bag のフォルダ。再生用 bag は `<bag>.replay` にできる |
| `rate`（replay） | `1.0` | 再生の速度の初期値。再生パネルで変えられる |
| `force_bake`（replay） | `false` | 再生用 bag が最新でも作り直す |

コミット固定版を取り込むときは、rabbits_ws で `vcs import src < gamma.repos`。

## ビルド・テスト

```bash
colcon build --packages-up-to rabbits_bringup
colcon test --packages-select rabbits_bringup
colcon test-result --verbose
```

## 運用上の注意

- 偽ファームを再起動したら、launch 全体を再起動する。擬似端末が変わるため。bridge だけの再起動はそのままできる
- launch は install 側の rviz 設定を開く。rviz で保存した設定を残したいときは、rabbits_gui の `src` 側へコピーしてコミットする
- bag の見直しは、bag のフォルダに書き込める場所で起動する。初回は、bag の隣に再生用 bag（元とほぼ同じ大きさ）を作る
- `gamma.repos` は、機体のマイルストーンごとに更新する。rabbits_ws で `vcs export --exact src` を実行し、出力を写す。共通ライブラリは、ファームウェアが submodule で参照しているものと同じコミットにする

## 設計方針

- 各パッケージは自分の役割に閉じ、組み合わせはここで持つ。C++ は置かず、launch と設定だけにする
- 実機の launch は、bridge が終了したら（シリアルが開けない、USB が抜けた）全体を終える。つなぎ直しは launch の中で行わず、起動側（systemd など）が起動し直す

## ライセンス

MIT。[LICENSE](./LICENSE) を参照。
