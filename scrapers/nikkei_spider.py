import httpx
from bs4 import BeautifulSoup

class NikkeiSpider:
    def __init__(self):
        self.base_url = "https://www.nikkei.com"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "ja,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
        }
    
    def fetch_homepage(self):
        """获取日经新闻首页"""
        try:
            # 尝试使用代理访问日本网站
            proxy_url = "http://127.0.0.1:33210"
            
            try:
                # 使用 httpx 的正确代理配置方式
                transport = httpx.HTTPTransport(proxy=proxy_url)
                
                with httpx.Client(transport=transport) as client:
                    response = client.get(self.base_url, headers=self.headers, timeout=30)
                    response.raise_for_status()
                    print("✅ 通过代理成功访问日经新闻")
                    return response.text
            except Exception as proxy_error:
                print(f"⚠️  代理连接失败: {proxy_error}，尝试直连...")
                # 代理失败时尝试直连
                with httpx.Client() as client:
                    response = client.get(self.base_url, headers=self.headers, timeout=30)
                    response.raise_for_status()
                    print("✅ 直连成功访问日经新闻")
                    return response.text
                    
        except Exception as e:
            print(f"❌ Error fetching Nikkei homepage: {e}")
            return None
    
    def parse_headlines(self, html):
        """解析日经新闻头条标题"""
        if not html:
            return []
        
        soup = BeautifulSoup(html, "lxml")
        headlines = []
        
        # 日经新闻的头条通常在特定区域
        selectors = [
            ".m-miM09_title a",      # 主要头条
            ".m-articleList_title a", # 文章列表标题
            ".k-card__title a",       # 卡片标题
            ".headline a",            # 头条区域
            ".title a",               # 通用标题
            "h1 a, h2 a, h3 a"        # 标题标签
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                for elem in elements[:10]:  # 只取前10条
                    title = elem.get_text(strip=True)
                    if not title or len(title) < 5:
                        continue
                    
                    # 获取完整链接
                    href = elem.get("href", "")
                    if href and not href.startswith("http"):
                        href = self.base_url + href if href.startswith("/") else self.base_url + "/" + href
                    
                    # 过滤重要新闻：经济、金融、贸易、科技等
                    keywords = ["経済", "金融", "貿易", "技術", "AI", "中国", "米国", "為替", "株価", "日経"]
                    if any(keyword in title for keyword in keywords):
                        headlines.append({
                            "title": title,
                            "url": href,
                            "published_at": "最新",  # 日经首页通常显示最新新闻
                            "source": "日経新聞"
                        })
                
                if headlines:
                    break
        
        # 如果没有找到特定格式，尝试通用选择器
        if not headlines:
            # 查找包含日经特色的标题
            all_links = soup.select("a")
            for link in all_links[:30]:
                title = link.get_text(strip=True)
                if 10 < len(title) < 150:  # 合理的标题长度
                    href = link.get("href", "")
                    if href and not href.startswith("http"):
                        href = self.base_url + href if href.startswith("/") else self.base_url + "/" + href
                    
                    # 检查是否是重要新闻
                    if any(keyword in title for keyword in ["日経", "Nikkei", "経済", "市場", "投資"]):
                        headlines.append({
                            "title": title,
                            "url": href,
                            "published_at": "最新",
                            "source": "日経新聞"
                        })
        
        return headlines[:5]  # 返回前5条
    
    def get_latest_headlines(self):
        """获取最新日经新闻头条"""
        html = self.fetch_homepage()
        headlines = self.parse_headlines(html)
        
        print(f"日経新聞爬虫: 成功抓取到 {len(headlines)} 条头条新闻")
        return headlines

if __name__ == "__main__":
    spider = NikkeiSpider()
    headlines = spider.get_latest_headlines()
    for i, item in enumerate(headlines, 1):
        print(f"{i}. {item['title']}")
        print(f"   链接: {item['url']}")
        print(f"   来源: {item['source']}")