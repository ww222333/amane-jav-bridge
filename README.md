# amane-jav-bridge

把 Amane 片库转成自定义资料源可用的 `/amane/{code}.json`。

## 飞牛：只贴 compose，从 Git 构建

新建项目，compose 填：

```yaml
services:
  amane-jav-bridge:
    build:
      context: https://github.com/ww222333/amane-jav-bridge.git#master
      args:
        BASE_IMAGE: docker.m.daocloud.io/library/python:3.12-slim
    container_name: amane-jav-bridge
    ports:
      - "8787:8787"
    environment:
      AMANE_URL: "http://192.168.1.4:8000"
      AMANE_TOKEN: "你的Token"
    restart: unless-stopped
```

然后构建启动。试查：`http://飞牛IP:8787/amane/番号.json`
