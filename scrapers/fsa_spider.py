import httpx
from bs4 import BeautifulSoup
import re

class FSASpider:
    def __init__(self):
        self.base_url = "https://www.fsa.go.jp"
        self.news_url = "https://www.fsa.go.jp/index.html"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "ja,en;q=0.9"
        }
    
    def fetch_news_page(self):
        """获取 FSA 新闻页面"""
        try:
            # 尝试使用代理访问日本网站
            proxy_url = "http://127.0.0.1:33210"
            
            try:
                # 使用 httpx 的正确代理配置方式
                transport = httpx.HTTPTransport(proxy=proxy_url)
                
                with httpx.Client(transport=transport) as client:
                    response = client.get(self.news_url, headers=self.headers, timeout=30)
                    response.raise_for_status()
                    print("✅ 通过代理成功访问 FSA")
                    return response.text
            except Exception as proxy_error:
                print(f"⚠️  代理连接失败: {proxy_error}，尝试直连...")
                # 代理失败时尝试直连
                with httpx.Client() as client:
                    response = client.get(self.news_url, headers=self.headers, timeout=30)
                    response.raise_for_status()
                    print("✅ 直连成功访问 FSA")
                    return response.text
                    
        except Exception as e:
            print(f"❌ Error fetching FSA news: {e}")
            return None
    
    def parse_news(self, html):
        """解析 FSA 新闻列表"""
        if not html:
            return []
        
        soup = BeautifulSoup(html, "lxml")
        news_list = []
        
        # FSA 网站新闻通常在首页的公告区域
        # 根据 FSA 网站结构，尝试多种选择器
        selectors = [
            ".news-list a",           # 新闻列表链接
            ".info-list a",           # 信息列表链接
            "#main .list a",          # 主要区域的列表链接
            ".announcement a",        # 公告链接
            ".whatsnew a",            # 最新信息链接
            "#topics a",              # 专题链接
            ".recent-news a",         # 最近新闻链接
            "article a",              # 文章链接
            ".news-item a",           # 新闻项链接
            "a[href*='news']",        # 包含 news 的链接
            "a[href*='release']",     # 包含 release 的链接
            "a[href*='announce']"     # 包含 announce 的链接
        ]
        
        # 先尝试找到新闻区域
        news_areas = soup.select("#main, .main-content, .content, .news-area, .information")
        
        for area in news_areas[:3]:  # 检查前3个可能的区域
            for selector in selectors:
                items = area.select(selector)
                if items:
                    for item in items[:15]:  # 只取前15条
                        title = item.get_text(strip=True)
                        if not title or len(title) < 5:
                            continue
                        
                        # 获取完整链接
                        href = item.get("href", "")
                        if href and not href.startswith("http"):
                            href = self.base_url + href if href.startswith("/") else self.base_url + "/" + href
                        
                        # 检查是否包含 FSA 相关关键词
                        fsa_keywords = ["金融庁", "FSA", "金融", "銀行", "証券", "保険", "行政", "政策", "監視", "規制"]
                        if any(keyword in title for keyword in fsa_keywords):
                            # 尝试找到日期信息
                            parent = item.parent
                            date_text = "最新"
                            
                            # 在父元素中查找日期
                            if parent:
                                date_elem = parent.select_one("time, .date, .news-date, .published")
                                if date_elem:
                                    date_text = date_elem.get_text(strip=True)
                            
                            news_list.append({
                                "title": title,
                                "url": href,
                                "published_at": date_text,
                                "source": "FSA"
                            })
                    
                    if news_list:
                        break
            
            if news_list:
                break
        
        # 如果仍然没有找到，尝试在整个页面中搜索
        if not news_list:
            for selector in selectors:
                items = soup.select(selector)
                if items:
                    for item in items[:20]:
                        title = item.get_text(strip=True)
                        if len(title) > 5 and len(title) < 200:  # 合理的标题长度
                            href = item.get("href", "")
                            if href and not href.startswith("http"):
                                href = self.base_url + href if href.startswith("/") else self.base_url + "/" + href
                            
                            # 检查是否包含 FSA 相关关键词
                            if any(keyword in title for keyword in ["金融庁", "FSA", "金融", "銀行", "証券"]):
                                news_list.append({
                                    "title": title,
                                    "url": href,
                                    "published_at": "最新",
                                    "source": "FSA"
                                })
        
        # 去重
        unique_news = []
        seen_titles = set()
        for news in news_list:
            if news['title'] not in seen_titles:
                unique_news.append(news)
                seen_titles.add(news['title'])
        
        return unique_news[:5]  # 返回前5条
    
    def get_latest_news(self):
        """获取最新 FSA 新闻"""
        html = self.fetch_news_page()
        
        # 调试：输出 HTML 片段，帮助诊断问题
        if html and len(html) > 500:
            print(f"DEBUG: 获取到的 HTML 前500字符: {html[:500]}")
        
        news_list = self.parse_news(html)
        
        print(f"FSA 爬虫: 成功抓取到 {len(news_list)} 条监管新闻")
        return news_list

if __name__ == "__main__":
    spider = FSASpider()
    news = spider.get_latest_news()
    for i, item in enumerate(news, 1):
        print(f"{i}. {item['title']}")
        print(f"   链接: {item['url']}")
        print(f"   时间: {item['published_at']}")