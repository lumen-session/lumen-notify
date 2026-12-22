# lumen-notify

lumen-notify: the notification daemon.

A link in a notification is visited to show what it leads to. `lumen-notify --previews off` stops that
(`on` or `toggle` to get it back); `--dnd` switches "do not disturb".

Part of [Lumen](https://github.com/lumen-session/lumen-session). Split out of `madkoding/lumen-wm`, with its history.

## Build

```sh
meson setup build --prefix=$PREFIX && meson install -C build
```

## Test

At run time and in its tests it uses: [lumen-common](https://github.com/lumen-session/lumen-common), [lumen-wm](https://github.com/lumen-session/lumen-wm), [lumen-themes](https://github.com/lumen-session/lumen-themes). From a checkout of
[lumen-session](https://github.com/lumen-session/lumen-session), with this repository in `components/lumen-notify`:

```sh
./fetch.sh && ./build.sh $PREFIX lumen-notify && ./test.sh $PREFIX lumen-notify
```
