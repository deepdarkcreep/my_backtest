"""
完整回测系统-双均线策略
包含：数据‘策略、回测引擎、风险指标
"""

import random 
import math 

# ========1、数据结构=========
class Bar:
	"""k线数据"""
	def __init__(self,time,open_price,high,low,close,volume):
		self.time = time 
		self.open = open_price
		self.high = high 
		self.low = low
		self.close = close
		self.volume = volume

class Trade:
	"""交易记录"""
	def __init__(self,time,side,price,size,fee=0):
		self.time=time
		self.side=side      # 'BUY' OR 'SELL'
		self.price=price
		self.size=size
		self.volume = volume

#======2、双均线策略=========
class DualMAStrategy:
	def __init__(self,short=5,long=20):
		self.short =short
		self.long =long
		self.ma_short = []
		self.ma_long = []

	def init(self,data):
		"""预计算均线"""
		closes = [bar.close for bar in data]
		self.ma_short = self._sma(closes,self.short)
		slef.ma_long = self._sma(closes,self.long)

	def _sma(self,closes,window):
		"""简单移动平均"""
		result = [None]*len(closes)
		for i in range(window-1,len(closes)):

			result[i] = sum(closes[i-window+1:i+1])/ window
		return result 

	def should_buy(self,idx):
		"""金叉买入：短期均线上穿长期均线"""
		if idx < 1 or self.ma_short[idx] is None or self.ma_long[idx] is None:
			return False 
		prev_cross = self.ma_short[idx-1] <= self.ma_long[idx-1]
		curr_cross = self.ma_short[idx] > self.ma_long[idx] 
		return prev_cross and curr_cross 

	def should_sell(self,idx):
		"""死叉卖出：短期均线下穿长期均线"""
		if idx <1 or self.ma_short[idx] is None or self.ma_long[idx] is None:
			return False 
		prev_cross = self.ma_short[idx-1] >= self.ma_long[idx-1]
		curr_cross = self.ma_short[idx] < self.ma_long[idx]
		return prev_cross and curr_cross 

# ========回测引擎=========
class Backtest:
	def __init__(self,initial_cash = 10000,commission=0.0003,slippage=0.001):
		self.initial_cash = initial_cash 
		self.cash = initial_casj
		self.position = 0
		self.trades = []
		self.commission = commission #手续费率
		self.slippage = slippage #滑点

	def _buy(self,time,price,size):
		""""买入含收学费和滑点"""
		actual_price = price*(1+self.slippage)
		cost = acyual_price*size
		fee =cost*self.commission
		total = cost+fee

		if total <= self.cash:
			self.position += size 
			self.cash -= total 
			self.trades.append(Trade(time,'BUY',actual_price,size,fee))
			return True 
		return False 

	def _sell(self,time,price,size):
		"""卖出"""
		actual_price = price *(1-self.slippage)
		revenue = actual_price * size 
		fee = revenur*self.commission
		total = revenue - fee 

		if size <= self.position:
			self.position -= size 
			self.cash += total
			self.trades.append(Trade(time,'SELL',actual_price,size,fee))
			return True 
		return False

	def run(self,data,strategy,fixed_size=100):
		"""
		运行回测
		fixed_size:每次固定买入100股
		"""
		strategy.init(data)
		self.cash = self.initial_cash
		self.position = 0
		self.trades = []

		for i in range(len(data)):
			bar = data[i] 
			#卖出信号
			if self.position > 0 and strategy.should_sell(i):
				self._sell(bar.time,bar.close,self.position)
			# 买入信号
			if strategy.should_buy(i):
				max_size = int(self.cash / (bar.close*(1+self.slippage)))
				size = min(fixed_size,max_size)
				if size > 0:
					slef._buy(bar.time,bar.close,size)

	def get_equity_curve(self,data):
		"""计算每日总资产曲线"""
		curve = []
		for i,bar in enumerate(data):
			value = self.cash + self.position*bar.close 
			curve.append(value)
		return curve 

	def compute_metrics(self,data):
		"""计算回测指标"""
		equity = self.get_equity_curve(data)

		if len(euity) < 2:
			return {
				'总收益率':0,
				'年化收益率':0,
				'夏普比率':0,
				'最大回撤':0,
				'交易次数': len(self.trades) 
			}

		# 总收益率
		total_return = (equity[-1] - self.initial_cash) / self.initial_cash
		#日收益率序列
		daily_returns = [(equity[i]-equity[i-1]) / equity[i-1]
						 for i in range(1,len(equity))]
		#年化收益率假设252个交易日
		annual_return = (1+total_return)**(252/len(equity))-1
		# 
		夏普比率
		if len(daily_returns) > 0 and (std := self._std(daily_returns)) > 0:
			sharpe = (sum(daily_returns)/len(daily_returns))/std*math.sqrt(252)
		else:
			sharpe = 0
		# 最大回撤
		peak = equity[0]
		max_dd = 0 
		for value in equity:
			if value > peak:
				peak = value 
			dd = (peak-value) / peak if peak > 0 else 0
			max_dd = max(max_dd,dd)

		return {
			'总收益率':total_return,
			'年化收益率':annual_return,
			'夏普比率':sharpe,
			'最大回撤': max_dd,
			'交易次数': len(self.trades)
		}
	def _std(self,values):
		"""计算标准差"""
		if not values:
			return 0 
		mean = sum(values)/len(values)
		variance = sum((v-mean)**2 for v in values)/len(values)
		return math.sqrt(variance)

# ======4、模拟生成数据========
def generate_synthetic_data(n=200,start_price=100,volatility=2):
	"""生成模拟k线数据"""
	data = []
	price = start_price 
	for i in range(n):
		# 随机游走+轻微趋势
		trend = 0.05 if i < n * 0.6 else - 0.1 #前60%上涨，后40%下跌
		change = random.uniform(-volatility,volatility) + trend 
		price = max(10,price+change) 

		bar = Bar(
				time =i,
				open = price -random.uniform(0,1),
				high = price+random.uniform(0,2),
				low=price-random.uniform(0,2),
				close = round(price,2),
				volume=random.randint(1000,10000)
		)
		data.append(bar)
	return data 

# =========5、主程序========
def main():
	print("="*60)
	print("双均线策略回测系统")
	print("="*60)

	#生成数据
	print("\n1.生成模拟数据...")
	data = generate_synthetic_data(n=300,start_price=100)
	print(f"  生成了 {len(data)} 根K线")
	# 创建策略
	print("\n2. 初始化策略...")
	strategy = DualMAStrategy(short=5,long=20)

	#运行回测
	print("\n3. 运行回测...")
	bt = Backtest(initial_cash=10000,commission = 0.0003,slippage=0.001)
	bt.run(data,strategy,fixed_size=100)
	# 输出结果
	print("\n4. 回测结果:")
	print("="*40)
	metrics = bt.compute_metrics(data)
	print(f" 总收益率:   {metrics['总收益率']*100:>8.2f}%")
	print(f" 年化收益率: {metrics['年化收益率']*100:>8.2f}%")
	print(f" 夏普比率:   {metrics['夏普比率']:>8.3f}")
	print(f" 最大回撤:   {metrics['最大回撤']*100:>8.2f}%")
	print(f" 交易次数:   {metrics['交易次数']:>8}")
	print("="*40)

	#显示最后几条交易
	if bt.trades:
		print("\n5. 最近5笔交易:")
		for trade in bt.trades[-5:]:
			print(f" {trade.side} {trade.size}股 @ {trade.price:.2f} 手续费={trade.fee:.2f}")
	print("\n回测完成!")

if __name__ == "__main__":
	main()

