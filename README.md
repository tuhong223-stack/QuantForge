# QuantForge

[English](README.en.md) · [MIT](LICENSE) · [自动测试](../../actions/workflows/tests.yml)

用同一套成交规则回放历史行情和逐根模拟交易。每个账户处理一个线性合约，支持多空、同向加仓和整仓平仓。仅用 Python 3.10+ 标准库，无需密钥或网络连接。

## 运行

在仓库根目录执行

```sh
python -m unittest discover -v
python -m examples.demo
```

[完整示例](examples/demo.py) 用三根虚构 K 线验证两种模式的权益曲线一致。第一根收盘发出指令，第二根开盘按 51 买入 2 单位，最后按 54 平仓。零成本下，初始权益 1000 变为 1006。

```python
from quantforge import Bar, Limits, Order, replay, summarize

bars = [Bar(i, p, p, p, p) for i, p in enumerate([50, 51, 54])]
orders = {0: Order(2, stop=48, target=60)}
result = replay(bars, lambda bar, pos: orders.get(bar.time), 1000,
                limits=Limits(leverage=1, max_loss=10))
print(result.trades, result.rejections, summarize(result))
```

## 模块与执行规则

| 模块 | 用法 |
| --- | --- |
| [行情](quantforge/market.py) | Bar 接受开盘秒时间戳及开高低收量。candles(rows, start, end, interval) 解析 OKX 数组的毫秒时间、OHLC 和第 7 列成交量，按秒检查左闭右开区间。忽略未确认行，拒绝缺失、重复和错位。 |
| [回测](quantforge/engine.py) | replay 在每根已收盘 K 线后调用 decide(bar, position)，下一根开盘执行。末根收盘平仓。外部回调应只读取当时可用的数据。 |
| [纸盘](quantforge/paper.py) | PaperBroker.step(bar, order) 接收开盘前已知的订单，返回收盘权益。传 final=True 收盘结算。fee 和 slip 为单边比例。funding 为本期开盘持仓名义价值的成本率，正扣负收，回测传时间戳到费率的映射。 |
| [仓位](quantforge/position.py) | Order 正数做多，负数做空，零平仓，None 等待。同向加仓按数量加权，未指定的保护价沿用原值。反向加仓被拒绝。 |
| [风控](quantforge/risk.py) | Limits 在建仓和加仓时检查杠杆与止损预算 max_loss（金额，含预计成交成本）。maintenance 为维持保证金率，floor 为收盘权益下限。拒单记录在 rejections。 |
| [绩效](quantforge/performance.py) | summarize 从初始权益及收盘曲线计算收益和最大回撤。胜率以所有已平仓交易为分母，净损益含交易费及资金费。比例 0.01 表示 1%。 |

先结算资金费，再处理开盘跳空保护和订单。跳空强平优先，跳空止损按开盘价，止盈按目标价。盘中先检查不利方向上较近的强平或止损价，同根止盈止损以止损优先。强平或触及权益下限后停止开仓。止损预算无法保证跳空时的最大损失。

模型使用浮点数和全额成交，平仓余额最低为零。未模拟盘口、部分成交或交易所分级保证金。多标的独立回放不共享保证金。旧版 PaperAccount、backtest 和 classify_value 仍可从 quantforge 导入，旧版采用整数金额和固定手续费。

## 私有策略边界

将信号、标的筛选、账户记录及凭证保存在仓库之外。在本地程序中导入框架并传入回调。示例只使用合成订单。项目不连接实盘，不读取私人配置。发布前检查暂存文件，忽略规则无法保护已跟踪文件。
