# rabbits_bringup

[![CI](https://github.com/rabbits-robotics/rabbits_bringup/actions/workflows/ci.yml/badge.svg)](https://github.com/rabbits-robotics/rabbits_bringup/actions/workflows/ci.yml)

機体を動かすための横断 launch。各パッケージ（rabbits_bridge、rabbits_interface、rabbits_description、rabbits_sim、rabbits_gui）は自分の役割に閉じ、組み合わせはここで持つ。C++ は無く、launch（Python）と設定だけ。

| launch | 内容 |
|---|---|
| `gamma_sim.launch.py` | **実機なし**。偽ファーム（rabbits_sim）→ robot_bridge（device = pty のリンク）→ rabbits_gui の `gamma_rviz.launch.py`（Command / Actual の 2 体: ミキサー × 2 + robot_state_publisher × 2 + imu_footprint_node + rviz2）。操作は gamepad または game_client。PC 側が作る指令をモデルの関節の動きで確かめる |
| `gamma.launch.py` | **実機**。robot_bridge（実機のシリアル）+ 操作ノード。`rviz:=true` で rabbits_gui の `gamma_rviz.launch.py`（Command / Actual の 2 体）も起動（bridge の `joint_states` は `motor_joint_states` にリマップ）。`rviz:=false` では bridge が `joint_states` を直接出す |

```bash
# 偽ファームで（Dev Container 内。ゲームパッドは usbipd で WSL に渡す。rabbits_ws の README 参照）
ros2 launch rabbits_bringup gamma_sim.launch.py                          # gamepad + rviz
ros2 launch rabbits_bringup gamma_sim.launch.py input:=game_client
ros2 launch rabbits_bringup gamma_sim.launch.py rviz:=false input:=none   # 配管だけ。/actual/joint_states や /motor_commands を echo して確認
ros2 launch rabbits_bringup gamma_sim.launch.py gamepad:=onefun_ps4   # WSL2 + Onefun の PS4 互換機（背面ボタン付き）

# 実機で
ros2 launch rabbits_bringup gamma.launch.py device:=/dev/ttyUSB0
ros2 launch rabbits_bringup gamma.launch.py device:=/dev/serial/by-id/usb-FTDI_FT230X_Basic_UART_DP04TJ8I-if00-port0 rviz:=true   # 実機（USB-UART を by-id で固定）
ros2 launch rabbits_bringup gamma.launch.py device:=/dev/serial/by-id/usb-FTDI_FT230X_Basic_UART_DP04TJ8I-if00-port0 input:=game_client   # 本番の入力（ゲームモジュール。Pi の /dev/ttyAMA0）
```

引数:

| 名前 | 既定 | 意味 |
|---|---|---|
| `input` | `gamepad` | `gamepad`（joy_linux + gamepad_node）/ `game_client` / `none` |
| `rviz` | sim: `true`、実機: `false` | rviz2 を起動する（実機では 2 体表示の一式ごと） |
| `link_path`（sim） | `/tmp/gamma_fake` | 偽ファームの pty へのリンク。bridge の `device` に渡す |
| `device`（実機） | `/dev/ttyUSB0` | ファームのシリアル |
| `game_device`（実機） | `/dev/ttyAMA0` | ゲームモジュール（トランシーバーモジュール）の UART。`input:=game_client` のときだけ transceiver_module_bridge を上げる。Pi 5 は GPIO14/15 に直結（`config.txt` に `dtparam=uart0=on`） |
| `gamepad` | `dualshock4` | 軸とボタンの番号の組（rabbits_interface の `config/gamepad/<名前>.yaml`。`onefun_ps4` など） |
| `max_omni_vel` / `max_omni_rot_vel` | `0.4` m/s / `1.0` rad/s | 走り（既定）の並進・旋回速度。gamepad / game_client の両方に渡す。歩き（Ctrl / △）はその `walk_scale`（0.4）倍。fw の上限は 1.0 m/s / 3.0 rad/s。接地初日は gamma の Pi で 0.2 / 0.5 |

`gamma.launch.py` は robot_bridge（`input:=game_client` では transceiver_module_bridge も）が終了したら（シリアルが開けない、USB が抜けた）launch 全体を終える。Pi では systemd（robot_ws/gamma の `pi/gamma_launch.service`、`Restart=always`）が数秒後に起動し直してつなぎ直す。

`gamma_sim.launch.py` は偽ファームがリンクを作るのを待つため、robot_bridge を 1 秒遅らせて起動する。偽ファームを再起動したら launch 全体を再起動する（bridge だけの再起動は可）。

rviz の表示設定は rabbits_gui の `rviz/gamma.rviz`（Command は不透明、Actual は半透明。固定フレーム `base_footprint`）。launch は install 側のファイルを開くので、rviz で保存したものを残したいときは rabbits_gui の `src` 側へコピーしてコミットする。

`gamma.repos`: gamma を動かすのに必要なパッケージ一覧（`vcs import src < gamma.repos`）。2026-11-30 に実機で動いた状態のコミットで固定（rabcl は gamma_turret_fw の submodule と同じ 82aab0d）。開発で main を追うなら rabbits_ws の `default_package_list.repos`。更新は rabbits_ws/src で `vcs export --exact src` の出力を写す。
