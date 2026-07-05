import os
import os
import time
import httpx
from typing import Dict, List, Optional
from dotenv import load_dotenv

class DeepSeekAnalyzer:
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化 DeepSeek 分析器
        
        Args:
            api_key: DeepSeek API 密钥，如果为 None 则从 .env 文件或环境变量读取
        """
        # 加载项目根目录的 .env 文件
        env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
        
        if os.path.exists(env_path):
            # 使用 dotenv 加载环境变量
            load_dotenv(env_path)
            print(f"已加载环境变量文件: {env_path}")
        
        # 从环境变量读取 API Key
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY")
        
        # 调试信息
        print(f"DEBUG: Key exists: {bool(self.api_key)}")
        if self.api_key:
            print(f"DEBUG: Key length: {len(self.api_key)}")
        
        # 设置正确的 API 端点
        self.base_url = "https://api.deepseek.com/v1/chat/completions"
        
        # 如果 API Key 不存在，直接报错
        if not self.api_key:
            raise ValueError("""
错误: 未设置 DeepSeek API Key！

请执行以下操作之一：
1. 在项目根目录的 .env 文件中设置 DEEPSEEK_API_KEY=your_api_key_here
2. 设置环境变量 DEEPSEEK_API_KEY
3. 在代码中直接传入 api_key 参数

当前 .env 文件路径: {}
""".format(env_path))
        
        print(f"已加载 DeepSeek API Key (长度: {len(self.api_key)})")
        print(f"API 端点: {self.base_url}")
    
    def analyze_news(self, title: str, content: str = "", source: str = "CoinPost") -> Dict:
        """
        分析日文新闻，生成深度情报报告
        
        Args:
            title: 新闻标题
            content: 新闻内容摘要（可选）
            source: 新闻来源，用于定制分析维度
            
        Returns:
            Dict: 包含分析结果的字典
        """
        # 调试信息：显示当前分析的来源
        print(f"🔍 正在分析 {source} 来源的新闻: {title[:50]}...")
        
        prompt = self._build_analysis_prompt(title, content, source)
        
        try:
            response = self._call_deepseek_api(prompt)
            analysis_result = self._parse_analysis_response(response)
            print(f"✅ {source} 新闻分析完成")
            return analysis_result
        except Exception as e:
            print(f"❌ {source} 新闻分析失败: {e}")
            raise Exception(f"DeepSeek API 调用失败: {e}")
    
    def _build_analysis_prompt(self, title: str, content: str, source: str) -> str:
        """构建分析提示词"""
        
        # 处理内容参数 - 在外部定义，避免 f-string 中的复杂逻辑
        content_text = content if content else "暂无详细内容"
        
        # 根据来源定制分析维度
        if source == "FSA":
            # FSA 新闻：侧重合规风控、准入壁垒
            role_prompt = "你是一位资深的金融监管专家，专门研究日本金融厅的监管政策和合规要求。"
            analysis_focus = f"""
请分析以下日本金融厅的监管动态，重点关注对中国 Web3 出海项目的合规风控和准入壁垒：

**新闻标题**: {title}
**新闻摘要**: {content_text}
**来源**: 日本金融厅 (FSA)

请按照以下三个板块进行深度分析：

1. **政策背景**
   - 分析 FSA 监管政策的最新动向和监管意图
   - 解读该行政处罚或政策发布的监管信号
   - 评估对金融科技和 Web3 行业的监管影响

2. **核心变动**
   - 识别监管要求的具体变化和合规门槛
   - 分析准入壁垒和合规成本的变化
   - 评估对市场参与者的具体影响

3. **对华出海建议**
   - 针对中国 Web3 出海项目的合规风控建议
   - 分析监管风险点和应对策略
   - 提出合规准入和市场布局的具体建议
"""
        
        elif source == "日経新聞":
            # 日经新闻：侧重宏观经济、日经指数波动、中日贸易影响
            role_prompt = "你是一位资深的宏观经济分析师，专门研究日本经济和金融市场。"
            analysis_focus = f"""
请分析以下日经新闻的经济动态，重点关注宏观经济影响和金融市场波动：

**新闻标题**: {title}
**新闻摘要**: {content_text}
**来源**: 日経新聞

请按照以下三个板块进行深度分析：

1. **政策背景**
   - 分析日本宏观经济政策的最新动向
   - 解读日经指数波动背后的经济因素
   - 评估对中日贸易和投资环境的影响

2. **核心变动**
   - 识别经济指标和市场趋势的关键变化
   - 分析对 Web3 行业融资环境的影响
   - 评估可能带来的市场机会或风险

3. **对华出海建议**
   - 针对中国 Web3 出海项目的宏观经济策略建议
   - 分析汇率风险和投资时机
   - 提出基于经济周期的市场布局建议
"""
        
        else:
            # CoinPost 和其他来源：保持原有的 Web3 深度分析
            role_prompt = "你是一位资深的金融分析师，专门研究 Web3 和区块链领域的合规与市场机会。"
            analysis_focus = f"""
请分析以下日本新闻动态，重点关注对中国 Web3 出海项目的合规风险与市场机会：

**新闻标题**: {title}
**新闻摘要**: {content_text}
**来源**: {source}

请按照以下三个板块进行深度分析：

1. **政策背景**
   - 分析日本相关监管政策的最新动向
   - 解读该新闻反映的监管趋势
   - 评估对 Web3 行业的整体影响

2. **核心变动**
   - 识别新闻中的关键政策变化或市场动态
   - 分析这些变动对合规要求的具体影响
   - 评估可能带来的市场机会或风险

3. **对华出海建议**
   - 针对中国 Web3 出海项目的具体建议
   - 分析合规风险点和应对策略
   - 提出市场机会把握的建议
"""
        
        return f"""{role_prompt}

{analysis_focus}

请用中文输出分析结果，确保内容专业、实用。
"""
    
    def _call_deepseek_api(self, prompt: str) -> str:
        """调用 DeepSeek API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "deepseek-chat",
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位资深的金融分析师，专门研究 Web3 和区块链领域的合规与市场机会。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 2000,
            "stream": False  # 确保不启用流式传输
        }
        
        # 增强重试机制
        max_retries = 5  # 增加重试次数
        for attempt in range(max_retries):
            try:
                print(f"第 {attempt + 1} 次尝试调用 DeepSeek API...")
                
                # 禁用代理，直连 DeepSeek API
                with httpx.Client(trust_env=False) as client:
                    response = client.post(self.base_url, headers=headers, json=data, timeout=90)  # 延长超时时间
                    response.raise_for_status()
                    result = response.json()
                    
                    print("API 调用成功！")
                    return result["choices"][0]["message"]["content"]
                    
            except httpx.TimeoutException:
                if attempt == max_retries - 1:
                    raise Exception("API 调用超时，请检查网络连接")
                print(f"超时，第 {attempt + 1} 次重试...")
                time.sleep(3 * (attempt + 1))  # 递增等待时间：3s, 6s, 9s, 12s, 15s
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 401:
                    raise Exception(f"认证失败: {e.response.text}")
                elif e.response.status_code == 429:
                    if attempt == max_retries - 1:
                        raise Exception("API 调用频率限制，请稍后重试")
                    print(f"频率限制，第 {attempt + 1} 次重试...")
                    time.sleep(10 * (attempt + 1))  # 递增等待时间：10s, 20s, 30s, 40s, 50s
                else:
                    raise Exception(f"HTTP 错误: {e.response.status_code} - {e.response.text}")
                    
            except httpx.RemoteProtocolError as e:
                if attempt == max_retries - 1:
                    raise Exception(f"连接中断: {str(e)}")
                print(f"连接中断，第 {attempt + 1} 次重试...")
                time.sleep(5 * (attempt + 1))  # 递增等待时间：5s, 10s, 15s, 20s, 25s
                
            except Exception as e:
                if attempt == max_retries - 1:
                    raise Exception(f"API 调用失败: {str(e)}")
                print(f"API 错误，第 {attempt + 1} 次重试...")
                time.sleep(3 * (attempt + 1))  # 递增等待时间：3s, 6s, 9s, 12s, 15s
    
    def _parse_analysis_response(self, response_text: str) -> Dict:
        """解析 API 响应，提取结构化信息"""
        print(f"DEBUG: AI 原生返回内容: {response_text[:500]}...")
        
        # 如果 AI 返回失败或为空，提供默认值
        if not response_text or "error" in response_text.lower():
            print("⚠️  AI 返回内容异常，使用默认值")
            return {
                "policy_background": "分析暂时不可用，请检查网络",
                "core_changes": "分析暂时不可用，请检查网络", 
                "china_advice": "分析暂时不可用，请检查网络",
                "full_analysis": response_text if response_text else "AI 分析失败"
            }
        
        # 简单的解析逻辑，实际应用中可能需要更复杂的解析
        analysis_result = {
            "policy_background": self._extract_section(response_text, "政策背景"),
            "core_changes": self._extract_section(response_text, "核心变动"),
            "china_advice": self._extract_section(response_text, "对华出海建议"),
            "full_analysis": response_text
        }
        
        # 检查解析结果，如果某个字段为空，提供默认值
        for key in ["policy_background", "core_changes", "china_advice"]:
            if not analysis_result[key]:
                analysis_result[key] = "分析暂时不可用，请检查网络"
        
        print(f"DEBUG: 解析后的分析结果: {analysis_result}")
        
        return analysis_result
    
    def _extract_section(self, text: str, section_name: str) -> str:
        """从文本中提取特定章节内容"""
        lines = text.split('\n')
        section_content = []
        in_section = False
        
        for line in lines:
            if section_name in line:
                in_section = True
                continue
            elif in_section:
                if line.strip() and not line.startswith(' ') and '**' in line:
                    # 遇到下一个章节标题，停止提取
                    break
                section_content.append(line.strip())
        
        return '\n'.join([line for line in section_content if line])
    


def analyze_japanese_news(news_list: List[Dict]) -> List[Dict]:
    """
    批量分析日文新闻列表
    
    Args:
        news_list: 新闻列表，每个元素包含 title, url, source
        
    Returns:
        List[Dict]: 包含分析结果的新闻列表
    """
    analyzer = DeepSeekAnalyzer()
    analyzed_news = []
    
    for i, news in enumerate(news_list):
        source = news.get('source', 'CoinPost')
        print(f"正在分析第 {i+1} 条新闻 ({source}): {news['title']}")
        
        analysis = analyzer.analyze_news(news['title'], source=source)
        
        analyzed_news.append({
            "original_title": news["title"],
            "url": news["url"],
            "published_at": news["published_at"],
            "source": source,
            "analysis": analysis
        })
    
    return analyzed_news