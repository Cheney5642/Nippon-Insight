import os
import datetime
from scrapers.coinpost import CoinPostScraper
from scrapers.fsa_spider import FSASpider
from scrapers.nikkei_spider import NikkeiSpider
from core.analyzer import analyze_japanese_news
from core.notifier import send_daily_report

def generate_markdown_report(analyzed_news, report_path):
    """生成 Markdown 格式的行业报告"""
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # 按来源统计
    sources = {}
    for news in analyzed_news:
        source = news.get('source', '未知')
        sources[source] = sources.get(source, 0) + 1
    
    sources_summary = "、".join([f"{source}({count})" for source, count in sources.items()])
    
    markdown_content = f"""# Nippon Insight | 日本多源情报采集系统

**报告日期**: {today}  
**分析新闻数量**: {len(analyzed_news)} 条  
**数据来源**: {sources_summary}

---

"""
    
    # 按来源分组显示
    sources_grouped = {}
    for news in analyzed_news:
        source = news.get('source', '未知')
        if source not in sources_grouped:
            sources_grouped[source] = []
        sources_grouped[source].append(news)
    
    for source, source_news in sources_grouped.items():
        markdown_content += f"""## 🔹 {source}

"""
        
        for i, news_item in enumerate(source_news, 1):
            analysis = news_item['analysis']
            
            markdown_content += f"""### 报告 {i}: {news_item['original_title']}

**发布时间**: {news_item['published_at']}  
**原文链接**: [{news_item['url']}]({news_item['url']})

#### 📊 政策背景

{analysis.get('policy_background', '暂无分析')}

#### 🔄 核心变动

{analysis.get('core_changes', '暂无分析')}

#### 🚀 对华出海建议

{analysis.get('china_advice', '暂无分析')}

---

"""
    
    markdown_content += """
---

本报告由 Nippon Insight AI 引擎自动生成，专注日本 Web3 合规与市场动向。

**数据来源说明**:
- **CoinPost**: Web3 和区块链行业动态
- **FSA**: 日本金融厅监管政策和行政处罚  
- **日経新聞**: 宏观经济和金融市场波动
"""
    
    # 写入文件
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    
    return markdown_content

def collect_multisource_news():
    """收集多源新闻数据"""
    all_news = []
    
    print("=== AI 驱动的日本多源情报采集系统 ===")
    
    # 1. 抓取 CoinPost 新闻
    print("\n📰 开始抓取 CoinPost 最新新闻...")
    coinpost_scraper = CoinPostScraper()
    coinpost_news = coinpost_scraper.get_latest_news()
    all_news.extend(coinpost_news)
    
    # 2. 抓取 FSA 监管新闻
    print("\n🏛️  开始抓取日本金融厅监管新闻...")
    fsa_scraper = FSASpider()
    fsa_news = fsa_scraper.get_latest_news()
    all_news.extend(fsa_news)
    
    # 3. 抓取日经新闻头条
    print("\n📊 开始抓取日经新闻头条...")
    nikkei_scraper = NikkeiSpider()
    nikkei_news = nikkei_scraper.get_latest_headlines()
    all_news.extend(nikkei_news)
    
    print(f"\n✅ 多源采集完成！共收集到 {len(all_news)} 条新闻")
    
    # 按来源统计
    sources = {}
    for news in all_news:
        source = news.get('source', '未知')
        sources[source] = sources.get(source, 0) + 1
    
    print("\n📊 来源统计:")
    for source, count in sources.items():
        print(f"   {source}: {count} 条")
    
    return all_news

def main():
    # 收集多源新闻
    news_list = collect_multisource_news()
    
    if not news_list:
        print("未找到新闻，程序结束")
        return
    
    # 显示新闻列表（按来源分组）
    print("\n" + "="*60)
    print("新闻列表 (按来源分组)")
    print("="*60)
    
    sources_grouped = {}
    for news in news_list:
        source = news.get('source', '未知')
        if source not in sources_grouped:
            sources_grouped[source] = []
        sources_grouped[source].append(news)
    
    for source, source_news in sources_grouped.items():
        print(f"\n🔹 {source}:")
        for i, news in enumerate(source_news[:3], 1):  # 每个来源显示前3条
            print(f"   {i}. {news['title']}")
            print(f"      链接: {news['url']}")
            print(f"      时间: {news['published_at']}")
    
    # 深度分析新闻
    print("\n" + "="*60)
    print("开始多源深度分析...")
    print("="*60)
    
    analyzed_news = analyze_japanese_news(news_list)
    
    # 生成深度情报报告
    print("\n" + "="*60)
    print("开始生成 Markdown 行业报告...")
    print("="*60)
    
    # 创建报告文件路径
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    report_filename = f"日本Web3内参_{today}.md"
    report_path = os.path.join("reports", report_filename)
    
    # 生成 Markdown 报告
    markdown_content = generate_markdown_report(analyzed_news, report_path)
    
    print(f"✅ Markdown 报告已生成: {report_path}")
    print(f"📊 分析新闻数量: {len(analyzed_news)} 条")
    
    # 发送飞书推送
    print("\n" + "="*60)
    print("开始发送飞书推送...")
    print("="*60)
    
    push_success = send_daily_report(analyzed_news)
    
    if push_success:
        print("✅ 飞书推送发送成功")
    else:
        print("⚠️  飞书推送发送失败，但报告已生成")
    
    # 同时在终端显示部分内容
    print("\n" + "="*60)
    print("深度情报报告预览")
    print("="*60)
    
    for i, analyzed_news_item in enumerate(analyzed_news[:3], 1):  # 只显示前3条
        print(f"\n{'#'*50}")
        print(f"报告 {i}: {analyzed_news_item['original_title']}")
        print(f"来源: {analyzed_news_item.get('source', '未知')}")
        print(f"发布时间: {analyzed_news_item['published_at']}")
        print(f"原文链接: {analyzed_news_item['url']}")
        print(f"{'#'*50}")
        
        analysis = analyzed_news_item['analysis']
        
        print("\n📊 政策背景:")
        print(analysis.get('policy_background', '暂无分析'))
        
        print("\n🔄 核心变动:")
        print(analysis.get('core_changes', '暂无分析'))
        
        print("\n🚀 对华出海建议:")
        print(analysis.get('china_advice', '暂无分析'))
        
        print("\n" + "-"*50)

if __name__ == "__main__":
    main()