"""
股票查询服务模块
支持 A 股、港股、美股查询
"""

import json
import time


class StockService:
    """股票查询服务"""
    
    # API 配置
    SINA_API_URL = 'https://hq.sinajs.cn/list='
    TENCENT_API_URL = 'https://qt.gtimg.cn/q='
    
    # 股票代码映射（常见股票）
    STOCK_NAME_MAP = {
        '茅台': 'sh600519',
        '贵州茅台': 'sh600519',
        '比亚迪': 'sz002594',
        '腾讯': 'hk00700',
        '阿里巴巴': 'hk09988',
        '阿里': 'hk09988',
        '美团': 'hk03690',
        '拼多多': 'usPDD',
        '京东': 'usJD',
        '百度': 'usBIDU',
        '小米': 'hk01810',
        '宁德时代': 'sz300750',
        '隆基绿能': 'sh601012',
        '招商银行': 'sh600036',
        '中国平安': 'sh601318',
        '五粮液': 'sz000858',
        '中石油': 'sh601857',
        '工商银行': 'sh601398',
        '建设银行': 'sh601939',
        '农业银行': 'sh601288',
        '中国银行': 'sh601988',
    }
    
    def __init__(self):
        """初始化股票服务"""
        self._cache = {}
        self._cache_time = 30  # 缓存30秒
        
    def _get_stock_code(self, name):
        """
        获取股票代码
        
        参数:
            name: 股票名称或代码
            
        返回:
            股票代码
        """
        # 直接是代码
        if name.startswith(('sh', 'sz', 'hk', 'us')):
            return name
            
        # 查找映射
        if name in self.STOCK_NAME_MAP:
            return self.STOCK_NAME_MAP[name]
            
        # 尝试添加前缀
        if name.startswith('6'):
            return f'sh{name}'
        elif name.startswith(('0', '3')):
            return f'sz{name}'
        elif name.startswith('8'):
            return f'hk{name}'
            
        return name
        
    def get_stock_info(self, name):
        """
        获取股票信息
        
        参数:
            name: 股票名称或代码
            
        返回:
            股票信息字典，失败返回 None
        """
        code = self._get_stock_code(name)
        
        # 检查缓存
        if code in self._cache:
            cache_data, cache_time = self._cache[code]
            if time.time() - cache_time < self._cache_time:
                print(f"使用缓存股票数据: {name}")
                return cache_data
        
        try:
            import urequests
            
            # 使用腾讯 API（支持跨域）
            url = f"{self.TENCENT_API_URL}{code}"
            
            # 设置 referer 绕过限制
            headers = {
                'Referer': 'https://finance.qq.com',
                'User-Agent': 'Mozilla/5.0'
            }
            
            response = urequests.get(url, headers=headers, timeout=10)
            text = response.text
            
            # 解析返回数据
            # 格式: v_sh600519="1~贵州茅台~600519~...";
            if text and '~' in text:
                # 提取数据部分
                start = text.find('"') + 1
                end = text.rfind('"')
                data_str = text[start:end]
                
                parts = data_str.split('~')
                if len(parts) >= 45:
                    stock_info = {
                        'name': parts[1],           # 股票名称
                        'code': parts[2],           # 股票代码
                        'price': parts[3],          # 当前价格
                        'yesterday_close': parts[4], # 昨收
                        'open': parts[5],           # 今开
                        'high': parts[33],          # 最高
                        'low': parts[34],           # 最低
                        'volume': parts[36],        # 成交量（手）
                        'amount': parts[37],        # 成交额（万）
                        'change': parts[32],        # 涨跌额
                        'change_percent': parts[38], # 涨跌幅
                        'pe': parts[39],            # 市盈率
                        'market_cap': parts[44],    # 总市值（亿）
                        'pb': parts[46],            # 市净率
                    }
                    
                    # 缓存数据
                    self._cache[code] = (stock_info, time.time())
                    
                    print(f"获取股票成功: {stock_info['name']} {stock_info['price']}元")
                    return stock_info
                    
            print(f"解析股票数据失败: {text[:100]}")
            return None
            
        except Exception as e:
            print(f"获取股票异常: {e}")
            return None
            
    def get_multiple_stocks(self, names):
        """
        获取多只股票信息
        
        参数:
            names: 股票名称列表
            
        返回:
            股票信息列表
        """
        result = []
        for name in names:
            info = self.get_stock_info(name)
            if info:
                result.append(info)
        return result
        
    def format_stock(self, stock_info, emotion=False):
        """
        格式化股票信息
        
        参数:
            stock_info: 股票信息字典
            emotion: 是否添加情绪化语音
            
        返回:
            格式化后的字符串
        """
        if not stock_info:
            return "获取股票信息失败"
            
        if emotion:
            try:
                from modules.voice.emotion import EmotionVoice
                return EmotionVoice.format_stock(stock_info)
            except:
                pass
                
        name = stock_info['name']
        price = stock_info['price']
        change = stock_info['change']
        change_percent = stock_info['change_percent']
        high = stock_info['high']
        low = stock_info['low']
        
        # 判断涨跌
        change_float = float(change) if change else 0
        if change_float > 0:
            trend = "上涨"
        elif change_float < 0:
            trend = "下跌"
        else:
            trend = "平盘"
            
        return f"{name}当前价格{price}元，{trend}{change_percent}%，今日最高{high}元，最低{low}元"
        
    def format_simple(self, stock_info):
        """简化格式"""
        if not stock_info:
            return "获取失败"
            
        name = stock_info['name']
        price = stock_info['price']
        change_percent = stock_info['change_percent']
        
        change_float = float(change_percent.replace('%', '')) if change_percent else 0
        if change_float > 0:
            trend = "📈"
        elif change_float < 0:
            trend = "📉"
        else:
            trend = "➡️"
            
        return f"{trend}{name}: {price}元 ({change_percent})"


class FundService:
    """基金查询服务"""
    
    FUND_API_URL = 'https://fundgz.1234567.com.cn/js/'
    
    # 常见基金映射
    FUND_NAME_MAP = {
        '沪深300': '110020',
        '中证500': '160119',
        '创业板': '110026',
        '上证50': '110003',
        '白酒': '161725',
        '医药': '110023',
        '新能源': '161028',
        '半导体': '320007',
        '军工': '161024',
        '银行': '160631',
        '证券': '160633',
        '房地产': '160628',
        '传媒': '160629',
        '计算机': '160630',
        '有色金属': '160221',
        '煤炭': '161032',
        '钢铁': '502023',
        '农业': '164403',
        '环保': '164304',
        '传媒': '164818',
    }
    
    def __init__(self):
        self._cache = {}
        self._cache_time = 60
        
    def get_fund_info(self, name):
        """获取基金信息"""
        code = self.FUND_NAME_MAP.get(name, name)
        
        try:
            import urequests
            
            url = f"{self.FUND_API_URL}{code}.js"
            response = urequests.get(url, timeout=10)
            text = response.text
            
            # 解析 jsonpgz( {...} );
            start = text.find('{')
            end = text.rfind('}') + 1
            
            if start >= 0 and end > start:
                json_str = text[start:end]
                data = json.loads(json_str)
                
                fund_info = {
                    'name': data.get('name', ''),
                    'code': data.get('fundcode', ''),
                    'nav': data.get('dwjz', ''),      # 单位净值
                    'acc_nav': data.get('ljjz', ''),  # 累计净值
                    'change': data.get('gsz', ''),    # 估算净值
                    'change_percent': data.get('gszzl', ''),  # 估算涨跌幅
                    'date': data.get('jzrq', ''),     # 净值日期
                    'time': data.get('gztime', ''),   # 估算时间
                }
                
                return fund_info
                
        except Exception as e:
            print(f"获取基金异常: {e}")
            
        return None
        
    def format_fund(self, fund_info):
        """格式化基金信息"""
        if not fund_info:
            return "获取基金信息失败"
            
        name = fund_info['name']
        nav = fund_info['nav']
        change_percent = fund_info['change_percent']
        
        change_float = float(change_percent) if change_percent else 0
        if change_float > 0:
            trend = "📈"
        elif change_float < 0:
            trend = "📉"
        else:
            trend = "➡️"
            
        return f"{trend}{name}净值{nav}元，估算{change_percent}%"
