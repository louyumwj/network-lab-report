# Wireshark 抓包实验报告

从授权实验的 PCAP 文件还原帧级证据，核对协议字段并验证提交包。可单独安装的 Codex Skill。

## 使用示例

> $network-lab-report 请用提供的抓包对照讲义，列出 ARP 请求与应答的帧号，指出截图中无法验证的字段。

附上本次任务的材料。缺少实测记录时，先列出缺口，不以示例值填充报告。

## 安装与试用

在 PowerShell 中运行，建议使用 Python 3.11 或更新版本。如已有同名目录，请先比较版本。

~~~powershell
git clone https://github.com/louyumwj/network-lab-report.git "$HOME/.codex/skills/network-lab-report"
Set-Location "$HOME/.codex/skills/network-lab-report"
python -m pip install -r requirements.txt
~~~

新开 Codex 对话即可调用。分析需要 Wireshark 的 TShark。仅在已授权的实验环境采集数据。 以下命令需将示例文件名换为实际输入。

~~~shell
python scripts/analyze_capture.py sample.pcapng --output-dir analysis
~~~

## [工作流程](SKILL.md)

- [execution.md](references/execution.md)
- [protocol-analysis.md](references/protocol-analysis.md)
- [report-and-package.md](references/report-and-package.md)
- [analyze_capture.py](scripts/analyze_capture.py)
- [render_pdf.py](scripts/render_pdf.py)
- [verify_package.py](scripts/verify_package.py)

## 隐私

仅处理获准使用的材料。日志、截图和抓包可能包含身份信息、网络地址或凭据。原件留在本地，分享前逐项检查副本。
