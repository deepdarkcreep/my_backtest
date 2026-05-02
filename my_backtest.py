import random
import math

class Bar:
    def __init__(self, time, open_price, high, low, close, volume):
        self.time = time
        self.open = open_price
        self.high = high
        self.low = low
        self.close = close
        self.volume = volume

class Trade:
    def __init__(self, time, side, price, size, fee=0):
        self.time = time
        self.side = side
        self.price = price
        self.size = size
        self.fee = fee

class DualMAStrategy:
    def __init__(self, short=5, long=20):
        self.short = short
        self.long = long
        self.ma_short = []
        self.ma_long = []
    
    def init(self, data):
        closes = [bar.close for bar in data]
        self.ma_short = self._sma(closes, self.short)
        self.ma_long = self._sma(closes, self.long)
    
    def _sma(self, closes, window):
        result = [None] * len(closes)
        for i in range(window - 1, len(closes)):
            result[i] = sum(closes[i - window + 1:i + 1]) / window
        return result
    
    def should_buy(self, idx):
        if idx < 1:
            return False
        prev_short = self.ma_short[idx - 1]
        prev_long = self.ma_long[idx - 1]
        curr_short = self.ma_short[idx]
        curr_long = self.ma_long[idx]
        if None in [prev_short, prev_long, curr_short, curr_long]:
            return False
        return prev_short <= prev_long and curr_short > curr_long
    
    def should_sell(self, idx):
        if idx < 1:
            return False
        prev_short = self.ma_short[idx - 1]
        prev_long = self.ma_long[idx - 1]
        curr_short = self.ma_short[idx]
        curr_long = self.ma_long[idx]
        if None in [prev_short, prev_long, curr_short, curr_long]:
            return False
        return prev_short >= prev_long and curr_short < curr_long

class Backtest:
    def __init__(self, initial_cash=10000, commission=0.0003, slippage=0.001):
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.position = 0
        self.trades = []
        self.commission = commission
        self.slippage = slippage
    
    def _buy(self, time, price, size):
        actual_price = price * (1 + self.slippage)
        cost = actual_price * size
        fee = cost * self.commission
        total = cost + fee
        if total <= self.cash:
            self.position += size
            self.cash -= total
            self.trades.append(Trade(time, 'BUY', actual_price, size, fee))
            return True
        return False
    
    def _sell(self, time, price, size):
        actual_price = price * (1 - self.slippage)
        revenue = actual_price * size
        fee = revenue * self.commission
        total = revenue - fee
        if size <= self.position:
            self.position -= size
            self.cash += total
            self.trades.append(Trade(time, 'SELL', actual_price, size, fee))
            return True
        return False
    
    def run(self, data, strategy, fixed_size=100):
        strategy.init(data)
        self.cash = self.initial_cash
        self.position = 0
        self.trades = []
        for i in range(len(data)):
            bar = data[i]
            if self.position > 0 and strategy.should_sell(i):
                self._sell(bar.time, bar.close, self.position)
            if strategy.should_buy(i):
                max_size = int(self.cash / (bar.close * (1 + self.slippage)))
                size = min(fixed_size, max_size)
                if size > 0:
                    self._buy(bar.time, bar.close, size)
    
    def get_equity_curve(self, data):
        curve = []
        for bar in data:
            value = self.cash + self.position * bar.close
            curve.append(value)
        return curve
    
    def compute_metrics(self, data):
        equity = self.get_equity_curve(data)
        if len(equity) < 2:
            return {'总收益率': 0, '年化收益率': 0, '夏普比率': 0, '最大回撤': 0, '交易次数': len(self.trades)}
        total_return = (equity[-1] - self.initial_cash) / self.initial_cash
        daily_returns = [(equity[i] - equity[i-1]) / equity[i-1] for i in range(1, len(equity))]
        annual_return = (1 + total_return) ** (252 / len(equity)) - 1
        if daily_returns and (std := self._std(daily_returns)) > 0:
            sharpe = (sum(daily_returns) / len(daily_returns)) / std * math.sqrt(252)
        else:
            sharpe = 0
        peak = equity[0]
        max_dd = 0
        for value in equity:
            if value > peak:
                peak = value
            dd = (peak - value) / peak if peak > 0 else 0
            max_dd = max(max_dd, dd)
        return {'总收益率': total_return, '年化收益率': annual_return, '夏普比率': sharpe, '最大回撤': max_dd, '交易次数': len(self.trades)}
    
    def _std(self, values):
        if not values:
            return 0
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        return math.sqrt(variance)

def generate_synthetic_data(n=300, start_price=100, volatility=2):
    data = []
    price = start_price
    for i in range(n):
        trend = 0.05 if i < n * 0.6 else -0.1
        change = random.uniform(-volatility, volatility) + trend
        price = max(10, price + change)
        bar = Bar(i, price - random.uniform(0, 1), price + random.uniform(0, 2),
                  price - random.uniform(0, 2), round(price, 2), random.randint(1000, 10000))
        data.append(bar)
    return data

def main():
    print("=" * 60)
    print("双均线策略回测系统")
    print("=" * 60)
    print("\n1. 生成模拟数据...")
    data = generate_synthetic_data(n=300, start_price=100)
    print(f"   生成了 {len(data)} 根K线")
    print("\n2. 初始化策略...")
    strategy = DualMAStrategy(short=5, long=20)
    print("\n3. 运行回测...")
    bt = Backtest(initial_cash=10000, commission=0.0003, slippage=0.001)
    bt.run(data, strategy, fixed_size=100)
    print("\n4. 回测结果:")
    print("-" * 40)
    metrics = bt.compute_metrics(data)
    print(f"   总收益率:     {metrics['总收益率']*100:>8.2f}%")
    print(f"   年化收益率:   {metrics['年化收益率']*100:>8.2f}%")
    print(f"   夏普比率:     {metrics['夏普比率']:>8.3f}")
    print(f"   最大回撤:     {metrics['最大回撤']*100:>8.2f}%")
    print(f"   交易次数:     {metrics['交易次数']:>8}")
    print("-" * 40)
    if bt.trades:
        print("\n5. 最近5笔交易:")
        for trade in bt.trades[-5:]:
            print(f"   {trade.side} {trade.size}股 @ {trade.price:.2f} 手续费={trade.fee:.2f}")
    print("\n回测完成！")

if __name__ == "__main__":
    main()