
import sys, json
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import SM12_MicroCanal, SM12_DuelingLines, SM12_FadeOvershoot
from core.models import Asset
CLASS_MAP = {'SM12_MicroCanal': SM12_MicroCanal, 'SM12_DuelingLines': SM12_DuelingLines, 'SM12_FadeOvershoot': SM12_FadeOvershoot}
job = json.loads(sys.stdin.read())
cls = CLASS_MAP[job['class']]
asset = Asset.WIN if job['asset'] == 'WIN' else Asset.WDO
approved = []
for params in job['combos']:
    params.update(job.get('extra', {}))
    try:
        inst = cls({'id':'C','asset':asset,'description':'c','params':params,'max_daily_trades':job.get('max_daily',3),'allowed_directions':[1,-1],'lot_size':1})
        runner = BacktestRunner({'parquet_path':job['parquet'],'asset':asset,'strategies':[inst]})
        r = runner.run()
        pf, trades = r.get('profit_factor',0), r.get('total_trades',0)
        if pf >= 1.30 and trades >= 15:
            approved.append({'params':params,'trades':trades,'pf':pf,'wr':r.get('win_rate',0),'equity':r.get('equity_final',0)})
    except:
        pass
print(json.dumps(approved))
