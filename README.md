# amane-jav-bridge

把 Amane 片库转成自定义资料源可用的 `/amane/{code}.json`。

## 飞牛（拉现成镜像，同 jav-pilot 方式）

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
      AMANE_TOKEN: "你的Token"
    restart: unless-stopped
```

试查：`http://飞牛IP:8787/amane/番号.json`
