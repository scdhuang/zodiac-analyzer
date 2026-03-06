#!/usr/bin/env python3
"""
星座分析器 v2.0
基于语言特征和行为模式分析星座类型
新增：否定特征排除、混合星座识别、置信度分级
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field


@dataclass
class ZodiacMatch:
    """星座匹配结果"""
    name: str
    symbol: str
    element: str
    match_score: float
    key_traits: List[str]
    is_mixed: bool = False
    secondary: Optional['ZodiacMatch'] = None
    
    def get_confidence_level(self) -> str:
        """获取置信度级别"""
        if self.match_score >= 70:
            return "高度匹配"
        elif self.match_score >= 50:
            return "比较匹配"
        elif self.match_score >= 30:
            return "可能匹配"
        else:
            return "娱乐分析"


class ZodiacAnalyzer:
    """星座分析器"""
    
    BASE_URL = "https://open.feishu.cn/open-apis"
    
    # 星座特征库
    ZODIAC_TRAITS = {
        "白羊座": {
            "symbol": "♈",
            "element": "火",
            "keywords": ["冲动", "直接", "行动", "热情", "勇敢", "急躁", "竞争"],
            "language_patterns": [
                r"我要.*", r"现在就.*", r"马上.*", r"等不及.*",
                r"冲.*", r"干.*", r"来.*", r"快.*"
            ],
            "behavior_patterns": [
                "先行动", "直接", "冲动", "急躁", "竞争", "挑战",
                "不耐烦", "急性子", "果断", "勇敢"
            ],
            "speech_features": {
                "short_sentences": 0.9,
                "exclamation": 0.8,
                "active_voice": 0.9,
                "emotional": 0.8
            }
        },
        "金牛座": {
            "symbol": "♉",
            "element": "土",
            "keywords": ["务实", "稳定", "耐心", "固执", "享受", "品质", "保守", "多金", "入手", "升级", "性价比", "投入", "回报", "浪费", "值得"],
            "language_patterns": [
                r"慢慢来.*", r"稳妥.*", r"实在.*", r"值得.*",
                r"质量.*", r"品质.*", r"舒服.*", r"享受.*",
                r"入手.*", r"升级.*", r"买了.*", r"花钱.*",
                r"钱白.*", r"性价比.*", r"投入.*", r"浪费.*"
            ],
            "behavior_patterns": [
                "稳重", "耐心", "坚持", "固执", "务实", "保守",
                "按部就班", "不喜欢变化", "重视品质", "慢热",
                "入手", "升级", "购买", "投资", "品质", "配置"
            ],
            "speech_features": {
                "short_sentences": 0.3,
                "exclamation": 0.2,
                "active_voice": 0.5,
                "emotional": 0.3
            },
            "consumption_traits": {
                "willing_to_pay": 0.9,
                "multiple_purchases": 0.8,
                "upgrade_mentality": 0.9,
                "value_conscious": 0.8
            }
        },
        "双子座": {
            "symbol": "♊",
            "element": "风",
            "keywords": ["好奇", "善变", "聪明", "沟通", "适应", "多样", "灵活"],
            "language_patterns": [
                r"你知道吗.*", r"另一方面.*", r"或者.*", r"也许.*",
                r"我觉得.*", r"听说.*", r"还有.*", r"不过.*"
            ],
            "behavior_patterns": [
                "好奇", "善变", "灵活", "适应", "沟通", "社交",
                "兴趣广泛", "难以专注", "话题跳跃", "多才多艺"
            ],
            "speech_features": {
                "short_sentences": 0.7,
                "exclamation": 0.6,
                "active_voice": 0.7,
                "emotional": 0.5
            }
        },
        "巨蟹座": {
            "symbol": "♋",
            "element": "水",
            "keywords": ["敏感", "关怀", "家庭", "怀旧", "保护", "情感", "直觉"],
            "language_patterns": [
                r"我感觉.*", r"这让我想起.*", r"关心.*", r"在乎.*",
                r"温暖.*", r"舒服.*", r"家.*", r"回忆.*"
            ],
            "behavior_patterns": [
                "敏感", "关怀", "保护", "怀旧", "情绪化", "依赖",
                "重视家庭", "直觉", "温柔", "需要安全感"
            ],
            "speech_features": {
                "short_sentences": 0.4,
                "exclamation": 0.4,
                "active_voice": 0.4,
                "emotional": 0.9
            }
        },
        "狮子座": {
            "symbol": "♌",
            "element": "火",
            "keywords": ["自信", "领导", "慷慨", "魅力", "自尊", "戏剧", "表现"],
            "language_patterns": [
                r"我认为.*", r"我觉得.*", r"相信我.*", r"看我的.*",
                r"很棒.*", r"优秀.*", r"最好.*", r"第一.*"
            ],
            "behavior_patterns": [
                "自信", "领导", "慷慨", "魅力", "表现", "戏剧化",
                "自尊心强", "喜欢被关注", "保护弱小", "有魄力"
            ],
            "speech_features": {
                "short_sentences": 0.6,
                "exclamation": 0.9,
                "active_voice": 0.9,
                "emotional": 0.8
            }
        },
        "处女座": {
            "symbol": "♍",
            "element": "土",
            "keywords": ["完美", "细致", "分析", "实用", "服务", "挑剔", "谨慎"],
            "language_patterns": [
                r"但是.*", r"需要注意的是.*", r"细节.*", r"完善.*",
                r"改进.*", r"优化.*", r"准确.*", r"精确.*"
            ],
            "behavior_patterns": [
                "完美主义", "细致", "分析", "挑剔", "谨慎", "有条理",
                "注重细节", "不断改进", "服务他人", "谦虚"
            ],
            "speech_features": {
                "short_sentences": 0.3,
                "exclamation": 0.2,
                "active_voice": 0.5,
                "emotional": 0.2
            }
        },
        "天秤座": {
            "symbol": "♎",
            "element": "风",
            "keywords": ["和谐", "公平", "优雅", "外交", "合作", "犹豫", "美感"],
            "language_patterns": [
                r"双方.*", r"平衡.*", r"公平.*", r"考虑.*",
                r"也许.*", r"可能.*", r"协调.*", r"合作.*"
            ],
            "behavior_patterns": [
                "追求和谐", "公平", "优雅", "外交", "合作", "犹豫",
                "善于调解", "重视关系", "避免冲突", "需要他人意见"
            ],
            "speech_features": {
                "short_sentences": 0.4,
                "exclamation": 0.3,
                "active_voice": 0.5,
                "emotional": 0.5
            }
        },
        "天蝎座": {
            "symbol": "♏",
            "element": "水",
            "keywords": ["深刻", "强烈", "神秘", "洞察", "意志", "嫉妒", "极端"],
            "language_patterns": [
                r"真相.*", r"本质.*", r"绝对.*", r"彻底.*",
                r"深入.*", r"探究.*", r"秘密.*", r"隐私.*"
            ],
            "behavior_patterns": [
                "深刻", "强烈", "神秘", "洞察", "专注", "极端",
                "保护隐私", "难以信任", "意志坚定", "忠诚或报复"
            ],
            "speech_features": {
                "short_sentences": 0.5,
                "exclamation": 0.4,
                "active_voice": 0.6,
                "emotional": 0.7
            }
        },
        "射手座": {
            "symbol": "♐",
            "element": "火",
            "keywords": ["自由", "乐观", "冒险", "哲学", "诚实", "不安分", "探索"],
            "language_patterns": [
                r"我觉得.*", r"也许.*", r"可能.*", r"探索.*",
                r"自由.*", r"冒险.*", r"意义.*", r"未来.*"
            ],
            "behavior_patterns": [
                "追求自由", "乐观", "冒险", "探索", "不安分", "哲学",
                "喜欢旅行", "害怕承诺", "乐观面对", "容易承诺"
            ],
            "speech_features": {
                "short_sentences": 0.7,
                "exclamation": 0.7,
                "active_voice": 0.7,
                "emotional": 0.6
            }
        },
        "摩羯座": {
            "symbol": "♑",
            "element": "土",
            "keywords": ["务实", "野心", "自律", "责任", "严肃", "长远", "成就"],
            "language_patterns": [
                r"目标.*", r"计划.*", r"需要.*", r"应该.*",
                r"责任.*", r"成就.*", r"成功.*", r"努力.*"
            ],
            "behavior_patterns": [
                "务实", "有野心", "自律", "负责", "严肃", "长远规划",
                "目标导向", "稳扎稳打", "重视地位", "工作狂"
            ],
            "speech_features": {
                "short_sentences": 0.4,
                "exclamation": 0.2,
                "active_voice": 0.6,
                "emotional": 0.2
            }
        },
        "水瓶座": {
            "symbol": "♒",
            "element": "风",
            "keywords": ["独立", "创新", "理性", "人道", "独特", "疏离", "理想"],
            "language_patterns": [
                r"从.*看.*", r"理念.*", r"未来.*", r"创新.*",
                r"独特.*", r"不同.*", r"思考.*", r"理性.*"
            ],
            "behavior_patterns": [
                "独立", "创新", "理性", "独特", "疏离", "理想主义",
                "反传统", "关注社会", "友善但保持距离", "固执"
            ],
            "speech_features": {
                "short_sentences": 0.5,
                "exclamation": 0.4,
                "active_voice": 0.6,
                "emotional": 0.3
            }
        },
        "双鱼座": {
            "symbol": "♓",
            "element": "水",
            "keywords": ["敏感", "同情", "创造", "直觉", "梦想", "逃避", "浪漫"],
            "language_patterns": [
                r"好像.*", r"感觉.*", r"可能.*", r"梦想.*",
                r"浪漫.*", r"诗意.*", r"温柔.*", r"同情.*"
            ],
            "behavior_patterns": [
                "敏感", "同情心", "创造力", "直觉", "梦想", "逃避",
                "容易受影响", "浪漫", "理想化", "边界模糊"
            ],
            "speech_features": {
                "short_sentences": 0.4,
                "exclamation": 0.5,
                "active_voice": 0.4,
                "emotional": 0.9
            }
        }
    }
    
    ELEMENT_TRAITS = {
        "火": {
            "keywords": ["热情", "冲动", "自信", "行动", "直接", "活力"],
            "description": "热情、冲动、自信、行动派"
        },
        "土": {
            "keywords": ["务实", "稳定", "可靠", "细节", "谨慎", "实际"],
            "description": "务实、稳定、可靠、细节控"
        },
        "风": {
            "keywords": ["理性", "社交", "创新", "逻辑", "客观", "沟通"],
            "description": "理性、社交、创新、善沟通"
        },
        "水": {
            "keywords": ["敏感", "直觉", "情感", "同理", "暗示", "神秘"],
            "description": "敏感、直觉、情感丰富"
        }
    }
    
    def __init__(self):
        self.text = ""
        self.features = {}
    
    def analyze(self, text: str) -> Dict:
        """分析文本，返回星座匹配结果"""
        self.text = text
        
        # 1. 提取特征
        self.features = self._extract_features(text)
        
        # 2. 计算星座匹配度
        matches, negated_traits = self._calculate_matches(text)
        
        # 3. 计算综合分析指数
        comprehensive_indices = self._calculate_comprehensive_indices(text)
        
        # 4. 生成个性分析
        personality = self._analyze_personality()
        
        # 5. 生成相处建议
        advice = self._generate_advice(matches[0] if matches else None)
        
        return {
            "top_match": matches[0] if matches else None,
            "all_matches": matches[:3],
            "element_analysis": self._analyze_element(matches),
            "personality": personality,
            "advice": advice,
            "extracted_features": self.features,
            "negated_traits": negated_traits,
            "comprehensive_indices": comprehensive_indices
        }
    
    def _extract_features(self, text: str) -> Dict:
        """提取文本特征"""
        return {
            "language": self._analyze_language_features(text),
            "behavior": self._analyze_behavior_features(text),
            "thinking": self._analyze_thinking_features(text),
            "consumption": self._analyze_consumption_features(text)
        }
    
    def _analyze_language_features(self, text: str) -> Dict:
        """分析语言特征"""
        sentences = re.split(r'[。！？.!?]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        avg_length = sum(len(s) for s in sentences) / len(sentences) if sentences else 0
        
        return {
            "avg_sentence_length": avg_length,
            "exclamation_count": text.count('！') + text.count('!'),
            "sentence_count": len(sentences)
        }
    
    def _analyze_behavior_features(self, text: str) -> Dict:
        """分析行为特征"""
        behavior_keywords = {
            "冲动": ["冲动", "立即", "马上", "等不及", "直接", "快"],
            "谨慎": ["谨慎", "小心", "考虑", "思考", "分析", "稳妥"],
            "社交": ["朋友", "社交", "沟通", "交流", "讨论", "分享"],
            "独立": ["独立", "自己", "独自", "个人", "自由", "不受约束"],
            "领导": ["领导", "带领", "决定", "指挥", "负责", "主导"],
            "配合": ["配合", "协助", "支持", "合作", "团队", "一起"]
        }
        
        return {trait: sum(text.count(w) for w in words) 
                for trait, words in behavior_keywords.items()}
    
    def _analyze_thinking_features(self, text: str) -> Dict:
        """分析思维特征"""
        thinking_keywords = {
            "细节": ["细节", "具体", "精确", "准确", "仔细", "完善"],
            "大局": ["整体", "大局", "全面", "宏观", "长远", "战略"],
            "创新": ["创新", "新颖", "独特", "不同", "突破", "改变"],
            "传统": ["传统", "惯例", "常规", "习惯", "经验", "稳妥"],
            "情感": ["感觉", "感受", "心情", "情绪", "直觉", "内心"],
            "逻辑": ["逻辑", "推理", "分析", "理性", "客观", "事实"]
        }
        
        return {trait: sum(text.count(w) for w in words) 
                for trait, words in thinking_keywords.items()}
    
    def _analyze_consumption_features(self, text: str) -> Dict:
        """分析消费/投资特征"""
        consumption_keywords = {
            "购买行为": ["入手", "买了", "购买", "入手了", "下单", "消费"],
            "升级投资": ["升级", "提升", "换", "改造", "入手", "扩容"],
            "多金表现": ["四个", "多个", "全都要", "全部", "一起买"],
            "价值意识": ["性价比", "值得", "投入", "产出", "回报", "钱白花", "浪费"],
            "品质追求": ["品质", "质量", "配置", "性能", "更好的", "顶配"]
        }
        
        scores = {trait: sum(text.count(w) for w in words) 
                  for trait, words in consumption_keywords.items()}
        
        total_score = sum(scores.values())
        
        return {
            "scores": scores,
            "wealth_index": min(total_score * 10, 100),
            "is_wealthy": total_score > 3
        }
    
    def _calculate_comprehensive_indices(self, text: str) -> Dict:
        """计算综合分析指数 - 基于文本长度自适应权重"""
        indices = {}
        text_length = len(text)
        
        # 根据文本长度调整权重（短文本需要更高权重）
        base_weight = max(15, min(25, 500 / (text_length + 10)))
        
        # 1. 多金指数 (Wealth Index) - 金牛座核心
        wealth_keywords = ["入手", "升级", "购买", "花钱", "投入", "性价比", "值得", "浪费", "买了", "消费", "钱白"]
        wealth_score = sum(text.count(w) for w in wealth_keywords)
        indices["wealth_index"] = min(wealth_score * base_weight, 100)
        
        # 2. 冲动指数 (Impulse Index) - 白羊座核心
        impulse_keywords = ["冲动", "立即", "马上", "等不及", "直接", "快", "现在就", "急性子", "果断"]
        impulse_score = sum(text.count(w) for w in impulse_keywords)
        indices["impulse_index"] = min(impulse_score * base_weight, 100)
        
        # 3. 社交指数 (Social Index) - 狮子座/天秤座核心
        social_keywords = ["朋友", "社交", "沟通", "交流", "讨论", "分享", "聚会", "人脉", "团队", "合作"]
        social_score = sum(text.count(w) for w in social_keywords)
        indices["social_index"] = min(social_score * base_weight, 100)
        
        # 4. 完美指数 (Perfection Index) - 处女座核心
        perfect_keywords = ["完美", "细节", "精确", "准确", "仔细", "完善", "改进", "优化", "精致"]
        perfect_score = sum(text.count(w) for w in perfect_keywords)
        indices["perfection_index"] = min(perfect_score * base_weight, 100)
        
        # 5. 浪漫指数 (Romance Index) - 双鱼座/巨蟹座核心
        romance_keywords = ["浪漫", "梦想", "感觉", "温柔", "情感", "爱", "心动", "诗意", "温暖"]
        romance_score = sum(text.count(w) for w in romance_keywords)
        indices["romance_index"] = min(romance_score * base_weight, 100)
        
        # 6. 理性指数 (Rational Index) - 水瓶座/摩羯座核心
        rational_keywords = ["逻辑", "理性", "分析", "客观", "思考", "道理", "合理", "计划", "目标"]
        rational_score = sum(text.count(w) for w in rational_keywords)
        indices["rational_index"] = min(rational_score * base_weight, 100)
        
        # 7. 冒险指数 (Adventure Index) - 射手座核心
        adventure_keywords = ["冒险", "探索", "自由", "旅行", "尝试", "挑战", "突破", "新鲜", "有趣"]
        adventure_score = sum(text.count(w) for w in adventure_keywords)
        indices["adventure_index"] = min(adventure_score * base_weight, 100)
        
        # 8. 神秘指数 (Mystery Index) - 天蝎座核心
        mystery_keywords = ["神秘", "隐私", "秘密", "深沉", "洞察", "真相", "本质", "探究", "深沉"]
        mystery_score = sum(text.count(w) for w in mystery_keywords)
        indices["mystery_index"] = min(mystery_score * base_weight, 100)
        
        # 9. 稳定指数 (Stability Index) - 金牛座/摩羯座核心
        stability_keywords = ["稳定", "稳妥", "踏实", "可靠", "坚持", "持久", "长期", "安全", "保守"]
        stability_score = sum(text.count(w) for w in stability_keywords)
        indices["stability_index"] = min(stability_score * base_weight, 100)
        
        # 10. 创意指数 (Creativity Index) - 双子座/水瓶座核心
        creativity_keywords = ["创意", "创新", "想法", "独特", "新颖", "灵感", "有趣", "好玩", "新奇"]
        creativity_score = sum(text.count(w) for w in creativity_keywords)
        indices["creativity_index"] = min(creativity_score * base_weight, 100)
        
        return indices
    
    def _check_negation(self, text: str, keyword: str) -> bool:
        """检查关键词是否被否定"""
        negation_patterns = [
            rf"不{keyword}",
            rf"不是{keyword}",
            rf"不像{keyword}",
            rf"没有{keyword}",
            rf"并非{keyword}",
            rf"不太{keyword}",
        ]
        return any(re.search(pattern, text) for pattern in negation_patterns)
    
    def _calculate_matches(self, text: str) -> Tuple[List[ZodiacMatch], List[str]]:
        """计算与各星座的匹配度"""
        matches = []
        all_negated = []
        
        for name, traits in self.ZODIAC_TRAITS.items():
            score = 0
            matched_traits = []
            
            # 1. 关键词匹配 (30%)
            keyword_score = 0
            for keyword in traits["keywords"]:
                if keyword in text:
                    if self._check_negation(text, keyword):
                        all_negated.append(f"非{keyword}")
                        keyword_score -= 5
                    else:
                        keyword_score += 10
                        matched_traits.append(keyword)
            score += min(max(keyword_score, 0), 30)
            
            # 2. 语言模式匹配 (25%)
            pattern_score = sum(5 for pattern in traits["language_patterns"] 
                              if re.search(pattern, text))
            score += min(pattern_score, 25)
            
            # 3. 行为模式匹配 (25%)
            behavior_score = sum(3 for pattern in traits["behavior_patterns"] 
                               if pattern in text)
            score += min(behavior_score, 25)
            
            # 4. 语言特征匹配 (15%)
            lang_features = traits["speech_features"]
            feature_score = 0
            
            avg_len = self.features["language"]["avg_sentence_length"]
            excl = self.features["language"]["exclamation_count"]
            
            if (avg_len < 15 and lang_features["short_sentences"] > 0.5) or \
               (avg_len > 25 and lang_features["short_sentences"] < 0.5):
                feature_score += 3
            
            if (excl >= 2 and lang_features["exclamation"] > 0.5) or \
               (excl == 0 and lang_features["exclamation"] < 0.5):
                feature_score += 3
            
            score += feature_score
            
            # 5. 消费特征匹配 (10%)
            if "consumption_traits" in traits:
                cons_score = 0
                wealth_index = self.features.get("consumption", {}).get("wealth_index", 0)
                
                if wealth_index > 30:
                    cons_score += 5
                    matched_traits.append("多金")
                
                if self.features.get("consumption", {}).get("scores", {}).get("升级投资", 0) > 0:
                    cons_score += 5
                    matched_traits.append("升级配置")
                
                score += cons_score
            
            matches.append(ZodiacMatch(
                name=name,
                symbol=traits["symbol"],
                element=traits["element"],
                match_score=min(score, 100),
                key_traits=list(set(matched_traits))[:5]
            ))
        
        # 排序
        matches.sort(key=lambda x: x.match_score, reverse=True)
        
        # 混合星座识别（阈值从20调整为40，更容易触发）
        if len(matches) >= 2 and matches[0].match_score - matches[1].match_score < 40:
            matches[0].is_mixed = True
            matches[0].secondary = matches[1]
        
        return matches, list(set(all_negated))[:5]
    
    def _analyze_element(self, matches: List[ZodiacMatch]) -> Dict:
        """分析元素分布"""
        if not matches:
            return {}
        
        element_scores = {"火": 0, "土": 0, "风": 0, "水": 0}
        
        for match in matches[:5]:
            element_scores[match.element] += match.match_score / 100
        
        dominant = max(element_scores, key=element_scores.get)
        
        return {
            "dominant_element": dominant,
            "element_scores": element_scores,
            "element_description": self.ELEMENT_TRAITS[dominant]["description"]
        }
    
    def _analyze_personality(self) -> Dict:
        """生成个性分析"""
        behavior = self.features["behavior"]
        thinking = self.features["thinking"]
        
        return {
            "communication": "直接坦率，不绕弯子" if behavior.get("直接", 0) > behavior.get("谨慎", 0) 
                           else ("谨慎思考，措辞小心" if behavior.get("谨慎", 0) > 0 else "温和圆润，追求和谐"),
            "decision": "直觉驱动，快速决断" if behavior.get("冲动", 0) > behavior.get("谨慎", 0) else "深思熟虑，权衡利弊",
            "emotion": "感性丰富，情感外露" if thinking.get("情感", 0) > thinking.get("逻辑", 0) else "理性克制，情绪内敛",
            "stress": "独立面对，自我调节" if behavior.get("独立", 0) > behavior.get("配合", 0) else "寻求支持，倾诉释放"
        }
    
    def _generate_advice(self, top_match: Optional[ZodiacMatch]) -> Dict:
        """生成相处建议"""
        if not top_match:
            return {"dos": [], "donts": []}
        
        advice_map = {
            "火": {
                "dos": ["直接沟通，不要绕弯子", "给予肯定和认可", "提供行动机会和挑战", "保持热情和活力"],
                "donts": ["避免过度约束和限制", "不要拖延和犹豫", "避免消极和悲观", "不要忽视他们的想法"]
            },
            "土": {
                "dos": ["提供具体可行的方案", "给予时间和耐心", "重视质量和细节", "保持稳定和可靠"],
                "donts": ["避免突然的变化", "不要催促和施压", "避免空洞的承诺", "不要忽视实际问题"]
            },
            "风": {
                "dos": ["进行智力上的交流", "尊重他们的独立性", "提供新思路和观点", "保持开放和灵活"],
                "donts": ["避免情感绑架", "不要限制他们的自由", "避免固执己见", "不要忽视他们的想法"]
            },
            "水": {
                "dos": ["给予情感支持和理解", "耐心倾听和陪伴", "创造安全舒适的环境", "尊重他们的直觉"],
                "donts": ["避免冷漠和疏离", "不要批评和指责", "避免过度理性分析", "不要忽视他们的感受"]
            }
        }
        
        return advice_map.get(top_match.element, advice_map["火"])
    
    def format_report(self, result: Dict) -> str:
        """格式化分析报告"""
        top = result["top_match"]
        element = result["element_analysis"]
        personality = result["personality"]
        advice = result["advice"]
        consumption = result.get("extracted_features", {}).get("consumption", {})
        negated = result.get("negated_traits", [])
        indices = result.get("comprehensive_indices", {})
        
        confidence = top.get_confidence_level()
        confidence_emoji = {"高度匹配": "✅", "比较匹配": "🟢", "可能匹配": "🟡", "娱乐分析": "⚪"}.get(confidence, "⚪")
        
        report = f"""
🎯 星座分析结果

"""
        
        # 混合星座显示
        if top.is_mixed and top.secondary:
            report += f"最可能星座：{top.name} {top.symbol} + {top.secondary.name} {top.secondary.symbol} (混合特质)\n"
            report += f"主特质：{top.name} ({top.match_score}%) | 副特质：{top.secondary.name} ({top.secondary.match_score}%)\n"
        else:
            report += f"最可能星座：{top.name} {top.symbol} (匹配度: {top.match_score}%)\n"
        
        report += f"元素属性：{top.element}象星座 - {element.get('element_description', '')}\n"
        report += f"置信度：{confidence_emoji} {confidence}\n"
        
        if negated:
            report += f"🚫 排除特征：{', '.join(negated[:3])}\n"
        
        # 综合分析指数
        if indices:
            report += "\n📈 综合分析指数\n"
            report += self._format_indices_chart(indices)
        
        report += "\n📊 匹配度排行\n"
        
        for i, match in enumerate(result["all_matches"][:3], 1):
            traits_str = "、".join(match.key_traits[:3]) if match.key_traits else "特征明显"
            report += f"{i}. {match.name} {match.symbol} ({match.match_score}%) - {traits_str}\n"
        
        report += f"""
🔍 个性特征分析
• 沟通风格: {personality['communication']}
• 决策模式: {personality['decision']}
• 情感表达: {personality['emotion']}
• 压力反应: {personality['stress']}

💡 相处建议
✓ 建议:
"""
        for tip in advice.get("dos", []):
            report += f"  • {tip}\n"
        
        report += "\n✗ 避免:\n"
        for tip in advice.get("donts", []):
            report += f"  • {tip}\n"
        
        return report
    
    def _format_indices_chart(self, indices: Dict) -> str:
        """格式化指数图表"""
        # 按数值排序，只显示前6个有意义的指数
        sorted_indices = sorted(indices.items(), key=lambda x: x[1], reverse=True)
        
        index_names = {
            "wealth_index": "💰 多金指数",
            "impulse_index": "⚡ 冲动指数",
            "social_index": "🤝 社交指数",
            "perfection_index": "✨ 完美指数",
            "romance_index": "💕 浪漫指数",
            "rational_index": "🧠 理性指数",
            "adventure_index": "🎒 冒险指数",
            "mystery_index": "🔮 神秘指数",
            "stability_index": "🏔️ 稳定指数",
            "creativity_index": "💡 创意指数"
        }
        
        chart = ""
        for key, value in sorted_indices[:6]:
            if value > 10:  # 只显示有意义的指数
                bar_length = int(value / 5)  # 20个字符=100分
                bar = "█" * bar_length + "░" * (20 - bar_length)
                name = index_names.get(key, key)
                chart += f"{name}: {bar} {int(value)}\n"
        
        return chart


def main():
    """命令行入口"""
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python analyze_zodiac.py '<文本>'")
        print("示例: python analyze_zodiac.py '我喜欢直接表达，做事很快，不喜欢拖延'")
        return
    
    text = sys.argv[1]
    analyzer = ZodiacAnalyzer()
    result = analyzer.analyze(text)
    print(analyzer.format_report(result))


if __name__ == "__main__":
    main()
