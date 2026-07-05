import httpx
from bs4 import BeautifulSoup

class CoinPostScraper:
    def __init__(self):
        self.base_url = "https://coinpost.jp"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    
    def fetch_homepage(self):
        """获取首页内容"""
        try:
            # 尝试使用代理访问日本网站
            proxy_url = "http://127.0.0.1:33210"
            
            try:
                # 使用 httpx 的正确代理配置方式
                transport = httpx.HTTPTransport(proxy=proxy_url)
                
                with httpx.Client(transport=transport) as client:
                    response = client.get(self.base_url, headers=self.headers, timeout=30)
                    response.raise_for_status()
                    print("✅ 通过代理成功访问 CoinPost")
                    return response.text
            except Exception as proxy_error:
                print(f"⚠️  代理连接失败: {proxy_error}，尝试直连...")
                # 代理失败时尝试直连
                with httpx.Client() as client:
                    response = client.get(self.base_url, headers=self.headers, timeout=30)
                    response.raise_for_status()
                    print("✅ 直连成功访问 CoinPost")
                    return response.text
                    
        except Exception as e:
            print(f"❌ Error fetching homepage: {e}")
            return None
    
    def parse_news(self, html):
        """解析新闻列表"""
        if not html:
            return []
        
        soup = BeautifulSoup(html, "lxml")
        news_list = []
        
        # 尝试多种选择器来查找新闻文章
        selectors = [
            ".homelistnew-in",  # 最新新闻区域
            ".homelist-in",     # 其他新闻区域
            "article",           # article 标签
            ".post-list",       # post-list 类
            ".post"
        ]
        
        for selector in selectors:
            articles = soup.select(selector)
            if articles:
                for article in articles:
                    # 检查是否为 PR 内容，如果是则跳过
                    if article.select_one(".pr, .PR, .Pr, [class*='pr'], [class*='PR']"):
                        continue
                    
                    # 提取标题和链接
                    title_elem = None
                    link_elem = None
                    
                    # 尝试多种方式查找标题和链接
                    possible_title_selectors = [
                        ".homelnew-text a",
                        ".homelist-in-text a",
                        "h2 a",
                        "h3 a",
                        "a[href*='?p=']"
                    ]
                    
                    for title_selector in possible_title_selectors:
                        title_elem = article.select_one(title_selector)
                        if title_elem:
                            link_elem = title_elem
                            break
                    
                    if not title_elem:
                        continue
                    
                    title = title_elem.text.strip()
                    link = title_elem.get("href")
                    
                    # 确保链接是完整的
                    if link and not link.startswith("http"):
                        link = self.base_url + link
                    
                    # 提取发布时间
                    time = ""
                    possible_time_selectors = [
                        ".homelnewtimes",
                        ".hometimes",
                        "time",
                        ".post-date"
                    ]
                    
                    for time_selector in possible_time_selectors:
                        time_elem = article.select_one(time_selector)
                        if time_elem:
                            time = time_elem.text.strip()
                            break
                    
                    if title and link:
                        # 确保标题不包含 PR 相关内容
                        if "PR" in title.upper() or "プレスリリース" in title:
                            continue
                        
                        news_list.append({
                            "title": title,
                            "url": link,
                            "published_at": time
                        })
            
            # 如果已经找到足够的新闻，停止查找
            if len(news_list) >= 5:
                break
        
        return news_list
    
    def get_latest_news(self):
        """获取最新新闻列表"""
        html = self.fetch_homepage()
        return self.parse_news(html)