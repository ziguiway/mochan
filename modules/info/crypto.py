"""
加密货币查询服务模块
支持比特币、以太坊等主流币种
"""

import json
import time


class CryptoService:
    """加密货币查询服务"""
    
    # API 配置
    COINGECKO_API_URL = 'https://api.coingecko.com/api/v3'
    BINANCE_API_URL = 'https://api.binance.com/api/v3'
    
    # 币种映射（常见币种）
    CRYPTO_NAME_MAP = {
        '比特币': 'bitcoin',
        'btc': 'bitcoin',
        'BTC': 'bitcoin',
        '以太坊': 'ethereum',
        'eth': 'ethereum',
        'ETH': 'ethereum',
        '币安币': 'binancecoin',
        'bnb': 'binancecoin',
        'BNB': 'binancecoin',
        '瑞波币': 'ripple',
        'xrp': 'ripple',
        'XRP': 'ripple',
        '艾达币': 'cardano',
        'ada': 'cardano',
        'ADA': 'cardano',
        '索拉纳': 'solana',
        'sol': 'solana',
        'SOL': 'solana',
        '波卡': 'polkadot',
        'dot': 'polkadot',
        'DOT': 'polkadot',
        '狗狗币': 'dogecoin',
        'doge': 'dogecoin',
        'DOGE': 'dogecoin',
        '莱特币': 'litecoin',
        'ltc': 'litecoin',
        'LTC': 'litecoin',
        '链环': 'chainlink',
        'link': 'chainlink',
        'LINK': 'chainlink',
        ' Polygon': 'matic-network',
        'matic': 'matic-network',
        'MATIC': 'matic-network',
        '波场': 'tron',
        'trx': 'tron',
        'TRX': 'tron',
        '雪崩': 'avalanche-2',
        'avax': 'avalanche-2',
        'AVAX': 'avalanche-2',
        'Uniswap': 'uniswap',
        'uni': 'uniswap',
        'UNI': 'uniswap',
        'Cosmos': 'cosmos',
        'atom': 'cosmos',
        'ATOM': 'cosmos',
        'Filecoin': 'filecoin',
        'fil': 'filecoin',
        'FIL': 'filecoin',
        'ETC': 'ethereum-classic',
        'etc': 'ethereum-classic',
        '以太经典': 'ethereum-classic',
    }
    
    def __init__(self):
        """初始化加密货币服务"""
        self._cache = {}
        self._cache_time = 60  # 缓存60秒
        
    def _get_coin_id(self, name):
        """
        获取币种 ID
        
        参数:
            name: 币种名称或代码
            
        返回:
            CoinGecko ID
        """
        # 直接是 ID
        if name in self.CRYPTO_NAME_MAP.values():
            return name
            
        # 查找映射
        if name in self.CRYPTO_NAME_MAP:
            return self.CRYPTO_NAME_MAP[name]
            
        # 尝试小写
        name_lower = name.lower()
        if name_lower in self.CRYPTO_NAME_MAP:
            return self.CRYPTO_NAME_MAP[name_lower]
            
        return name_lower
        
    def get_price(self, name, currency='usd'):
        """
        获取币种价格
        
        参数:
            name: 币种名称或代码
            currency: 法币代码，默认 USD
            
        返回:
            价格信息字典，失败返回 None
        """
        coin_id = self._get_coin_id(name)
        
        # 检查缓存
        cache_key = f"{coin_id}_{currency}"
        if cache_key in self._cache:
            cache_data, cache_time = self._cache[cache_key]
            if time.time() - cache_time < self._cache_time:
                print(f"使用缓存币价数据: {name}")
                return cache_data
        
        try:
            import urequests
            
            # 使用 CoinGecko API（免费，无需 Key）
            url = f"{self.COINGECKO_API_URL}/simple/price?ids={coin_id}&vs_currencies={currency}&include_24hr_change=true&include_market_cap=true&include_24hr_vol=true"
            
            response = urequests.get(url, timeout=10)
            result = response.json()
            
            if coin_id in result:
                data = result[coin_id]
                price_info = {
                    'coin_id': coin_id,
                    'name': name,
                    'currency': currency,
                    'price': data.get(currency, 0),
                    'change_24h': data.get(f'{currency}_24h_change', 0),
                    'market_cap': data.get(f'{currency}_market_cap', 0),
                    'volume_24h': data.get(f'{currency}_24h_vol', 0),
                }
                
                # 缓存数据
                self._cache[cache_key] = (price_info, time.time())
                
                print(f"获取币价成功: {name} {price_info['price']} {currency.upper()}")
                return price_info
            else:
                print(f"获取币价失败: {result}")
                return None
                
        except Exception as e:
            print(f"获取币价异常: {e}")
            return None
            
    def get_multiple_prices(self, names, currency='usd'):
        """
        获取多个币种价格
        
        参数:
            names: 币种名称列表
            currency: 法币代码
            
        返回:
            价格信息列表
        """
        coin_ids = [self._get_coin_id(name) for name in names]
        ids_str = ','.join(coin_ids)
        
        try:
            import urequests
            
            url = f"{self.COINGECKO_API_URL}/simple/price?ids={ids_str}&vs_currencies={currency}&include_24hr_change=true"
            
            response = urequests.get(url, timeout=10)
            result = response.json()
            
            price_list = []
            for name in names:
                coin_id = self._get_coin_id(name)
                if coin_id in result:
                    data = result[coin_id]
                    price_list.append({
                        'coin_id': coin_id,
                        'name': name,
                        'currency': currency,
                        'price': data.get(currency, 0),
                        'change_24h': data.get(f'{currency}_24h_change', 0),
                    })
                    
            return price_list
            
        except Exception as e:
            print(f"获取多币种价格异常: {e}")
            return []
            
    def get_trending(self):
        """
        获取热门币种
        
        返回:
            热门币种列表
        """
        try:
            import urequests
            
            url = f"{self.COINGECKO_API_URL}/search/trending"
            response = urequests.get(url, timeout=10)
            result = response.json()
            
            if 'coins' in result:
                trending = []
                for item in result['coins'][:5]:  # 前5个
                    coin = item['item']
                    trending.append({
                        'id': coin.get('id', ''),
                        'name': coin.get('name', ''),
                        'symbol': coin.get('symbol', ''),
                        'market_cap_rank': coin.get('market_cap_rank', 0),
                        'thumb': coin.get('thumb', ''),
                    })
                return trending
                
        except Exception as e:
            print(f"获取热门币种异常: {e}")
            
        return []
        
    def get_global_data(self):
        """
        获取全球市场数据
        
        返回:
            市场数据字典
        """
        try:
            import urequests
            
            url = f"{self.COINGECKO_API_URL}/global"
            response = urequests.get(url, timeout=10)
            result = response.json()
            
            if 'data' in result:
                data = result['data']
                return {
                    'total_market_cap_usd': data.get('total_market_cap', {}).get('usd', 0),
                    'total_volume_usd': data.get('total_volume', {}).get('usd', 0),
                    'btc_dominance': data.get('market_cap_percentage', {}).get('btc', 0),
                    'eth_dominance': data.get('market_cap_percentage', {}).get('eth', 0),
                    'active_cryptocurrencies': data.get('active_cryptocurrencies', 0),
                    'markets': data.get('markets', 0),
                }
                
        except Exception as e:
            print(f"获取全球市场数据异常: {e}")
            
        return None
        
    def format_price(self, price_info, emotion=False):
        """
        格式化价格信息
        
        参数:
            price_info: 价格信息字典
            emotion: 是否添加情绪化语音
            
        返回:
            格式化后的字符串
        """
        if not price_info:
            return "获取币价失败"
            
        if emotion:
            try:
                from modules.voice.emotion import EmotionVoice
                return EmotionVoice.format_crypto(price_info)
            except:
                pass
                
        name = price_info['name']
        price = price_info['price']
        currency = price_info['currency'].upper()
        change = price_info['change_24h']
        market_cap = price_info.get('market_cap', 0)
        
        # 格式化价格
        if price >= 1000:
            price_str = f"{price:,.2f}"
        elif price >= 1:
            price_str = f"{price:.2f}"
        else:
            price_str = f"{price:.6f}"
            
        # 判断涨跌
        change_float = float(change) if change else 0
        if change_float > 0:
            trend = "上涨"
            change_str = f"上涨{change:.2f}%"
        elif change_float < 0:
            trend = "下跌"
            change_str = f"下跌{abs(change):.2f}%"
        else:
            trend = "平盘"
            change_str = "持平"
            
        # 格式化市值
        if market_cap >= 1e12:
            cap_str = f"{market_cap/1e12:.2f}万亿美元"
        elif market_cap >= 1e9:
            cap_str = f"{market_cap/1e9:.2f}十亿美元"
        else:
            cap_str = f"{market_cap:.0f}美元"
            
        return f"{name}当前价格{price_str}{currency}，24小时{change_str}，市值{cap_str}"
        
    def format_simple(self, price_info):
        """简化格式"""
        if not price_info:
            return "获取失败"
            
        name = price_info['name']
        price = price_info['price']
        change = price_info['change_24h']
        
        change_float = float(change) if change else 0
        if change_float > 0:
            trend = "上涨"
        elif change_float < 0:
            trend = "下跌"
        else:
            trend = "持平"
            
        return f"{name}: ${price:.2f} ({trend}{abs(change):.2f}%)"
        
    def format_global(self, global_data):
        """格式化全球市场数据"""
        if not global_data:
            return "获取市场数据失败"
            
        total_cap = global_data['total_market_cap_usd']
        btc_dom = global_data['btc_dominance']
        eth_dom = global_data['eth_dominance']
        
        if total_cap >= 1e12:
            cap_str = f"{total_cap/1e12:.2f}万亿美元"
        else:
            cap_str = f"{total_cap/1e9:.2f}十亿美元"
            
        return f"加密市场总市值{cap_str}，比特币占比{btc_dom:.1f}%，以太坊占比{eth_dom:.1f}%"


# 辅助函数
def get_btc_price():
    """获取比特币价格快捷函数"""
    service = CryptoService()
    return service.get_price('bitcoin')
    
def get_eth_price():
    """获取以太坊价格快捷函数"""
    service = CryptoService()
    return service.get_price('ethereum')
