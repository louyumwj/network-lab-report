# 执行与证据

## 环境选择

从活动接口、IPv4掩码、路由表和实际可达性选择接口与目标。不要在断开的以太网口抓包，也不要把Windows WLAN捕获直接当作原始802.11无线帧。讲义限定物理有线局域网时，虚拟NAT只是一种替代实测环境，需要在报告中解释并保留未满足的条件。

Windows检查`Get-NetAdapter`、`Get-NetIPConfiguration`，定位Wireshark安装及Npcap服务。`pktmon status`拒绝访问不等于已抓包。没有权限时先找已授权且可用的实验环境；如必须由用户批准权限，先完成不依赖权限的工作，说明具体阻塞。

若使用 VirtualBox 和 Ubuntu 客户机，先核对当前环境。以`VBoxManage list vms`和`showvminfo`重新确认状态，勿假定历史版本/接口/权限仍有效。先用guestcontrol执行`id`、`uname -r`、`ip -br a`、`ip route`，再建立任务专属临时共享目录。凭据仅用现有受保护的访问方式读取，不输出、不写进技能或交付包、不猜测密码。

有些定制内核没有bridge/veth模块，创建namespace拓扑会出现`Unknown device type`。先检查`modprobe`与模块目录，不为本实验擅自替换已完成内核实验的系统。现有NAT接口通常可用于ARP/IP封装实测，但DNS代理不是另一台物理PC，NAT的ICMP响应不证明外部真实往返时延或跳数。

## 实验1.1取证顺序

为每组实验使用独立命名的pcapng，保留接口与捕获条件，通常数秒到十余秒足够。使用低流量的指定目标，不扫描整个子网。

| 数据组 | 操作与应保存内容 |
|---|---|
| 基础 | 不设捕获过滤，短时ping及一个已知DNS查询；观察列表、详情、字节及后台流量 |
| 同网段 | 捕获前删除指定目标的邻居条目；捕获`arp or icmp`；ping同网段端点；记录前后缓存 |
| 跨网段 | 删除指定网关条目；捕获`arp or icmp`；ping可达外部IP；记录默认路由 |
| 捕获过滤对照 | 清除指定目标条目，捕获条件改为`icmp`，检查映射建立后文件中无ARP |
| GUI与导出 | 真实启动/停止图形捕获或复用已有截图；选择显示分组导出，不覆盖原始文件 |

以下变量代表当前已测出的值；先验证目标与路由再执行。清缓存只作用于指定条目，避免清空整个宿主机缓存：

```bash
ip neigh show dev "$IFACE"
ip route get "$EXTERNAL_IP"
sudo ip neigh flush to "$PEER_IP" dev "$IFACE"
sudo dumpcap -i "$IFACE" -s 65535 -f 'arp or icmp' \
  -a duration:10 -w "$CAPTURE_PATH"
```

抓包启动后在独立执行通道运行ping并等待捕获结束；同步阻塞到停止才运行ping会错过流量。Linux使用`ping -n -c`，Windows使用`ping -n`；Linux的`-n`不是次数。修改数据长度仅在本次任务需要时进行。

## 文件与工具恢复

- Dumpcap是Wireshark的采集组件，TShark负责命令行解码；报告如实写明分工，不能把命令行操作写成已做的GUI操作。需要操作截图时打开同一文件并使用真实GUI，不绘制假界面。
- 抓包保留原文件。曾出现TShark/Wireshark拒绝直接读取vboxsf共享目录文件，连root也失败；先读取到客户机本地临时目录并对比SHA-256，再分析。不要因权限报错修改原字节或编造“已解码”。
- 用`--local-copy`运行分析脚本可执行上述复制，输出记录原始路径、字节数与哈希。该选项适用于只读分析，不解决实时捕获权限。
- `gui.font_name`在某些Wireshark版本已废弃，先查当前首选项而非照搬。详情全部展开的快捷键曾为`Ctrl+Right`；以当前菜单为准，截图确认展开后再裁切。
- 无窗口管理器的Xvfb环境可使用Wireshark进程对应窗口ID调整尺寸，避免对多个窗口盲目使用`head/tail`，从而截到重叠窗口。启动GUI可能立即退出，应检查日志而非只看启动返回值。
- 如果只能获取Wireshark CLI输出，保留它但不声称GUI截图或现场考核完成。不得借口排版自动补画截图。

## 后续实验1.2

先读讲义确认ping数据长度、DF/TTL、IP分片和traceroute要求。按操作系统选正确命令，记录每次命令与对应文件。外部不回包、TTL超时缺失、NAT代理或防火墙均按实测分析；没有分片就不能用理论偏移冒充实测分片。不要为了“补全”而无限重试不可达目标。未经本次实测的参数配方不写成完成记录。
