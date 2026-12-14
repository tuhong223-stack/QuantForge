# QuantForge
Open-source quantitative trading framework for backtesting, paper trading, risk management and performance analysis.

## 离线示例

仅需 Python 3.10+ 标准库。在仓库根目录运行 `python -m unittest -v` 即可验证示例。

```python
from quantforge import PaperAccount, backtest

# 虚构行情。金额统一用整数最小货币单位，数量为正表示买入，负表示卖出。
events = [(10, 2), (12, 0), (15, -2), (16, 0)]
print(backtest(events, cash=100, fee=1))  # [100, 99, 105, 106]

account, equity = PaperAccount(100).step(price=12, order=2, fee=1)
print(account.cash, account.units, equity)  # 75 2 99
```

回测按输入顺序处理单一资产。每笔指令在下一条报价全额成交，最后一条指令不成交。
模拟账户的 step 方法使用传入价格立即成交。每笔非零成交收取固定费用。
余额不足或出现空头仓位时抛出 ValueError。模型不考虑滑点、流动性或部分成交。

classify_value 用于区分字段缺失、空值、无效值、零和正数。字段缺失时传入 present=False。
本项目不连接券商或交易所。请将私人策略、密钥和账户记录保存在仓库之外。

## License

[MIT](LICENSE)
