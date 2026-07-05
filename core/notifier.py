import os
import requests
import datetime
from typing import List, Dict
from dotenv import load_dotenv

class FeishuNotifier:
    def __init__(self):
        """初始化飞书通知器"""
        # 加载环境变量
        env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
        if os.path.exists(env_path):
            load_dotenv(env_path)
        
        self.webhook_url = os.getenv("FEISHU_WEBHOOK_URL")
        
        if not self.webhook_url:
            print("⚠️  未设置 FEISHU_WEBHOOK_URL，飞书推送功能将不可用")
    
    def _extract_ai_summary(self, analysis: Dict, max_length: int = 30) -> str:
        """从 AI 分析结果中提取摘要"""
        # 优先使用对华出海建议作为摘要，这是最核心的干货
        summary = analysis.get('china_advice', '')
        if not summary or summary == "分析暂时不可用，请检查网络":
            summary = analysis.get('core_changes', '')
        if not summary or summary == "分析暂时不可用，请检查网络":
            summary = analysis.get('policy_background', '暂无分析内容')
        
        # 清理文本，移除换行和多余空格
        summary = summary.replace('\n', ' ').replace('\r', ' ').strip()
        
        # 限制长度，确保显示核心信息
        if len(summary) > max_length:
            summary = summary[:max_length] + "..."
        
        return summary
    
    def _get_source_icon(self, source: str) -> str:
        """获取来源对应的图标"""
        icons = {
            "FSA": "🏛️",
            "日経新聞": "📊", 
            "CoinPost": "📰",
            "未知": "❓"
        }
        return icons.get(source, "📄")
    
    def _build_feishu_card(self, analyzed_news: List[Dict]) -> Dict:
        """构建飞书富文本卡片"""
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        
        # 按来源分组并统计
        sources_grouped = {}
        source_counts = {}
        for news in analyzed_news:
            source = news.get('source', '未知')
            if source not in sources_grouped:
                sources_grouped[source] = []
                source_counts[source] = 0
            sources_grouped[source].append(news)
            source_counts[source] += 1
        
        # 构建卡片内容
        elements = []
        
        # 标题
        elements.append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**Nippon Insight | 日本行业情报（{today}）**"
            }
        })
        
        elements.append({"tag": "hr"})
        
        # 按来源添加新闻 - 显示每条新闻的核心出海建议
        for source, source_news in sources_grouped.items():
            if source_news:
                icon = self._get_source_icon(source)
                
                # 显示来源标题和统计
                elements.append({
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"{icon} **{source}** ({source_counts[source]}条)"
                    }
                })
                
                # 显示该来源的前2条新闻的核心建议
                for i, news in enumerate(source_news[:2], 1):
                    title_short = news['original_title'][:25] + "..." if len(news['original_title']) > 25 else news['original_title']
                    core_advice = self._extract_ai_summary(news['analysis'])
                    
                    elements.append({
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**{i}. {title_short}**\n🚀 **核心建议**: {core_advice}"
                        }
                    })
                
                elements.append({"tag": "hr"})
        
        # 详细统计信息
        total_news = len(analyzed_news)
        
        # 构建统计字符串
        stats_parts = []
        for source, count in source_counts.items():
            if source == "FSA":
                stats_parts.append(f"🏛️ FSA {count}条")
            elif source == "日経新聞":
                stats_parts.append(f"📊 日経 {count}条")
            elif source == "CoinPost":
                stats_parts.append(f"📰 Web3 {count}条")
            else:
                stats_parts.append(f"{source} {count}条")
        
        stats_text = " | ".join(stats_parts)
        
        elements.append({
            "tag": "note",
            "elements": [
                {
                    "tag": "lark_md",
                    "content": f"📊 **今日采集统计**\n{stats_text}\n\n🔗 **详细报告**: 项目 reports/ 目录"
                }
            ]
        })
        
        return {
            "msg_type": "interactive",
            "card": {
                "config": {
                    "wide_screen_mode": True
                },
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": "Nippon Insight 情报推送"
                    },
                    "template": "blue"
                },
                "elements": elements
            }
        }
    
    def send_to_feishu(self, analyzed_news: List[Dict]) -> bool:
        """发送消息到飞书"""
        if not self.webhook_url:
            print("❌ 飞书 Webhook URL 未设置，跳过推送")
            return False
        
        if not analyzed_news:
            print("⚠️  没有分析结果，跳过飞书推送")
            return False
        
        try:
            # 构建卡片消息
            card_data = self._build_feishu_card(analyzed_news)
            
            # 发送请求
            response = requests.post(
                self.webhook_url,
                json=card_data,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    print("✅ 飞书消息推送成功")
                    return True
                else:
                    print(f"❌ 飞书推送失败: {result.get('msg', '未知错误')}")
                    return False
            else:
                print(f"❌ 飞书推送 HTTP 错误: {response.status_code}")
                return False
                
        except requests.exceptions.Timeout:
            print("❌ 飞书推送超时")
            return False
        except requests.exceptions.ConnectionError:
            print("❌ 飞书推送连接错误")
            return False
        except Exception as e:
            print(f"❌ 飞书推送异常: {e}")
            return False

def send_daily_report(analyzed_news: List[Dict]) -> bool:
    """发送每日报告到飞书"""
    notifier = FeishuNotifier()
    return notifier.send_to_feishu(analyzed_news)

if __name__ == "__main__":
    # 测试代码
    test_news = [
        {
            "original_title": "测试新闻标题 - FSA 监管政策更新",
            "source": "FSA",
            "analysis": {
                "policy_background": "日本金融厅加强对虚拟货币交易所的监管",
                "core_changes": "要求更严格的反洗钱措施",
                "china_advice": "中国出海项目应加强合规建设"
            }
        },
        {
            "original_title": "测试新闻标题 - 日经指数波动分析",
            "source": "日経新聞", 
            "analysis": {
                "policy_background": "日本央行维持宽松货币政策",
                "core_changes": "日经指数受全球经济影响波动",
                "china_advice": "关注汇率风险和市场时机"
            }
        }
    ]
    
    result = send_daily_report(test_news)
    print(f"测试结果: {'成功' if result else '失败'}")