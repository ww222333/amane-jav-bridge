# amane-jav-bridge

把 Amane 片库转成自定义资料源可用的 `/amane/{code}.json`。

返回字段含 `cover` / `poster` / `thumb`（绝对 URL）。本地资源图需配置 `AMANE_IMAGE_TOKEN`，否则外站拉图可能 401。

## 飞牛

```yaml
services:
  amane-jav-bridge:
    image: ghcr.io/ww222333/amane-jav-bridge:latest
    pull_policy: always
    container_name: amane-jav-bridge
    ports:
      - "8787:8787"
    environment:
      AMANE_URL: "http://192.168.1.4:8000"
      AMANE_TOKEN: "你的API Token"
      AMANE_IMAGE_TOKEN: "你的图片 Token"
    restart: unless-stopped
```

自定义资料源：`cover` → `cover`，`poster` → `poster`。
