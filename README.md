# 深入剖析 Kubernetes

极客时间《深入剖析 Kubernetes》专栏（张磊）的文章存档，共 54 篇，由 HTML 源文件转换为 Markdown 格式。

## 目录结构

```
.
├── HTML/                  # 原始 HTML 源文件（54 个）
├── Markdown/              # 转换后的单篇 Markdown 文件（54 个）
├── all.md                 # 所有文章合并为单一文件（16148 行）
├── convert_html_to_md.py  # HTML → Markdown 转换脚本
└── postprocess_md.py      # Markdown 后处理脚本
```

## 文章列表

| # | 标题 |
|---|------|
| 00 | 开篇词：打通"容器技术"的任督二脉 |
| 01 | 预习篇：小鲸鱼大事记（一）初出茅庐 |
| 02 | 预习篇：小鲸鱼大事记（二）崭露头角 |
| 03 | 预习篇：小鲸鱼大事记（三）群雄并起 |
| 04 | 预习篇：小鲸鱼大事记（四）尘埃落定 |
| 05 | 白话容器基础（一）：从进程说开去 |
| 06 | 白话容器基础（二）：隔离与限制 |
| 07 | 白话容器基础（三）：深入理解容器镜像 |
| 08 | 白话容器基础（四）：重新认识 Docker 容器 |
| 09 | 从容器到容器云：谈谈 Kubernetes 的本质 |
| 10 | Kubernetes 一键部署利器：kubeadm |
| 11 | 从 0 到 1：搭建一个完整的 Kubernetes 集群 |
| 12 | 牛刀小试：我的第一个容器化应用 |
| 13 | 为什么我们需要 Pod？ |
| 14 | 深入解析 Pod 对象（一）：基本概念 |
| 15 | 深入解析 Pod 对象（二）：使用进阶 |
| 16 | 编排其实很简单：谈谈"控制器"模型 |
| 17 | 经典 PaaS 的记忆：作业副本与水平扩展 |
| 18 | 深入理解 StatefulSet（一）：拓扑状态 |
| 19 | 深入理解 StatefulSet（二）：存储状态 |
| 20 | 深入理解 StatefulSet（三）：有状态应用实践 |
| 21 | 容器化守护进程的意义：DaemonSet |
| 22 | 撬动离线业务：Job 与 CronJob |
| 23 | 声明式 API 与 Kubernetes 编程范式 |
| 24 | 深入解析声明式 API（一）：API 对象的奥秘 |
| 25 | 深入解析声明式 API（二）：编写自定义控制器 |
| 26 | 基于角色的权限控制：RBAC |
| 27 | 聪明的微创新：Operator 工作原理解读 |
| 28 | PV、PVC、StorageClass，这些到底在说啥？ |
| 29 | PV、PVC 体系是不是多此一举？从本地持久化卷谈起 |
| 30 | 编写自己的存储插件：FlexVolume 与 CSI |
| 31 | 容器存储实践：CSI 插件编写指南 |
| 32 | 浅谈容器网络 |
| 33 | 深入解析容器跨主机网络 |
| 34 | Kubernetes 网络模型与 CNI 网络插件 |
| 35 | 解读 Kubernetes 三层网络方案 |
| 36 | 为什么说 Kubernetes 只有 soft multi-tenancy？ |
| 37 | 找到容器不容易：Service、DNS 与服务发现 |
| 38 | 从外界连通 Service 与 Service 调试"三板斧" |
| 39 | 谈谈 Service 与 Ingress |
| 40 | Kubernetes 的资源模型与资源管理 |
| 41 | 十字路口上的 Kubernetes 默认调度器 |
| 42 | Kubernetes 默认调度器调度策略解析 |
| 43 | Kubernetes 默认调度器的优先级与抢占机制 |
| 44 | Kubernetes GPU 管理与 Device Plugin 机制 |
| 45 | 幕后英雄：SIG-Node 与 CRI |
| 46 | 解读 CRI 与容器运行时 |
| 47 | 绝不仅仅是安全：Kata Containers 与 gVisor |
| 48 | Prometheus、Metrics Server 与 Kubernetes 监控体系 |
| 49 | Custom Metrics：让 Auto Scaling 不再"食之无味" |
| 50 | 让日志无处可逃：容器日志收集与管理 |
| 51 | 谈谈 Kubernetes 开源社区和未来走向 |
| 52 | 答疑：在问题中解决问题，在思考中产生思考 |
| 53 | 结束语：Kubernetes 赢开发者赢天下 |

## 脚本说明

### `convert_html_to_md.py`

将 `HTML/` 目录下的原始 HTML 文件批量转换为 Markdown，输出到 `Markdown/`。

```bash
python3 convert_html_to_md.py
```

### `postprocess_md.py`

对 `Markdown/` 中的文件进行后处理，并生成 `all.md`：

- 删除文章开头 末尾的版权声明、上下篇导航、留言入口，以及留言列表 方便观看
- 保留有作者回复的精选留言，删除无回复的留言
- 将全部 54 篇合并输出为 `all.md`

```bash
python3 postprocess_md.py
```
