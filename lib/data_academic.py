# -*- coding: utf-8 -*-
"""Hand-curated linguistic resources for academic English.

Everything here is plain data used by ``analyze.py``. The lists are deliberately
compact but cover the constructions that actually carry meaning in journal
articles, so that extracted items are worth learning rather than noise.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Sentence frames: what the writer is doing + how the frame is built
# ---------------------------------------------------------------------------
PATTERNS = [
    # --- establishing the territory ---------------------------------------
    {
        "key": "growing_body",
        "name": "a growing body of X suggests that…",
        "cat": "引出背景",
        "re": r"\b(?:a\s+)?(?:growing|increasing|large|substantial|considerable|expanding)\s+body\s+of\s+(?:evidence|literature|research|work|studies)\b",
        "skeleton": "A growing body of {evidence/research} suggests that + 从句",
        "note": "开篇建立研究领域的热度。比 'many studies' 更正式，暗示证据在累积。",
    },
    {
        "key": "recent_years",
        "name": "In recent years, X has …",
        "cat": "引出背景",
        "re": r"\bin\s+recent\s+years\b",
        "skeleton": "In recent years, {研究者/领域} have increasingly + 动词",
        "note": "时间锚点式开头，把读者带入当前讨论。常与 increasingly / growing attention 连用。",
    },
    {
        "key": "widely_recognized",
        "name": "It is widely recognized that…",
        "cat": "引出背景",
        "re": r"\bit\s+is\s+(?:widely|generally|increasingly|commonly)\s+(?:recognized|acknowledged|accepted|assumed|agreed)\s+that\b",
        "skeleton": "It is widely {recognized} that + 从句",
        "note": "把某个判断包装成领域共识，为后文的转折或补充铺路。",
    },
    {
        "key": "has_been_extensively",
        "name": "X has been extensively studied",
        "cat": "引出背景",
        "re": r"\bhas\s+been\s+(?:extensively|widely|intensively|long)\s+(?:studied|examined|investigated|documented|debated)\b",
        "skeleton": "{主题} has been extensively + 过去分词",
        "note": "被动语态淡化施事，突出研究对象的受关注程度。",
    },
    # --- the gap ----------------------------------------------------------
    {
        "key": "little_known",
        "name": "Little is known about…",
        "cat": "指出空白",
        "re": r"\b(?:little|nothing)\s+is\s+known\s+about\b|\bwe\s+know\s+little\s+about\b",
        "skeleton": "Little is known about + 名词短语",
        "note": "最直接的 gap 句式。用 little/nothing 而非 not known，语气更学术。",
    },
    {
        "key": "remains_unclear",
        "name": "It remains unclear whether…",
        "cat": "指出空白",
        "re": r"\b(?:it\s+)?remains?\s+(?:unclear|unknown|an\s+open\s+question|poorly\s+understood)\b",
        "skeleton": "It remains unclear {whether/how/why} + 从句",
        "note": "把未解问题客观化：不是“我没找到”，而是“领域尚未清楚”。",
    },
    {
        "key": "prior_focused",
        "name": "Prior work has focused on…",
        "cat": "指出空白",
        "re": r"\b(?:prior|previous|earlier|existing|past)\s+(?:work|research|studies|literature|scholarship)\s+(?:has|have)\s+(?:focused|examined|documented|shown|tended)\b",
        "skeleton": "Prior {work} has focused on + X, leaving Y unexamined",
        "note": "先承认前人做了什么，再暗示没做什么——gap 的经典铺垫方式。",
    },
    {
        "key": "overlooked",
        "name": "X has been largely overlooked",
        "cat": "指出空白",
        "re": r"\b(?:largely|mostly|surprisingly|notably)\s+(?:overlooked|neglected|ignored|underexplored)\b",
        "skeleton": "{变量/机制} has been largely overlooked",
        "note": "评价性 gap：不仅说没人研究，还暗示“本应被研究”。",
    },
    {
        "key": "address_gap",
        "name": "To address this gap, we…",
        "cat": "提出目的",
        "re": r"\bto\s+(?:address|fill|close|bridge|remedy)\s+(?:this|these|the)\s+(?:gap|gaps|lacuna|lacunae|shortcoming)\b",
        "skeleton": "To address this gap, we + 动词",
        "note": "从 gap 转向本文动作的枢纽句，常出现在引言最后一段开头。",
    },
    {
        "key": "present_study",
        "name": "The present study examines…",
        "cat": "提出目的",
        "re": r"\b(?:the|this)\s+(?:present|current)\s+(?:study|paper|article|research|work|analysis)\s+(?:examines|investigates|explores|tests|aims|seeks|reports|proposes|develops)\b",
        "skeleton": "The present study {examines} + 研究对象",
        "note": "第三人称自指，比 we examine 更克制，常见于摘要和方法部分。",
    },
    {
        "key": "we_ask",
        "name": "We ask whether…",
        "cat": "提出目的",
        "re": r"\bwe\s+(?:ask|examine|test|investigate|explore|argue|propose|hypothesize|contend|show|demonstrate|find)\b",
        "skeleton": "We {argue} that + 从句",
        "note": "第一人称主动句，直接亮出作者立场，是人文学科与社科的高频写法。",
    },
    # --- method -----------------------------------------------------------
    {
        "key": "drawing_on",
        "name": "Drawing on X, we…",
        "cat": "描述方法",
        "re": r"\bdrawing\s+on\b|\bbuilding\s+on\b|\bdeparting\s+from\b",
        "skeleton": "Drawing on {理论/数据}, we + 动词",
        "note": "说明理论或数据来源，同时把本文定位为对既有传统的延续或修正。",
    },
    {
        "key": "we_used",
        "name": "We used X to…",
        "cat": "描述方法",
        "re": r"\bwe\s+(?:used|employed|applied|collected|analyzed|analysed|conducted|administered|recruited|sampled)\b",
        "skeleton": "We used {方法/数据} to + 动词",
        "note": "方法部分的标准主动句。注意时态：具体操作多用过去时。",
    },
    {
        "key": "data_from",
        "name": "Data come from…",
        "cat": "描述方法",
        "re": r"\b(?:data|sample|participants|respondents)\s+(?:were|was|come|comes|drawn|collected)\b",
        "skeleton": "Data were drawn from {来源}",
        "note": "交代样本来源。were drawn from / were collected between 是固定搭配。",
    },
    {
        "key": "as_shown_in",
        "name": "As shown in Figure X, …",
        "cat": "描述方法",
        "re": r"\bas\s+(?:shown|illustrated|reported|noted|displayed|summarized|summarised)\s+in\s+(?:figure|table|section|appendix)\b",
        "skeleton": "As shown in {Figure 1}, + 从句",
        "note": "把图表接入论证的桥句，避免让读者自己找对应关系。",
    },
    # --- results ----------------------------------------------------------
    {
        "key": "we_find",
        "name": "We find that…",
        "cat": "报告结果",
        "re": r"\bwe\s+(?:find|found|observe|observed|show|show(?:ed)?|report|reported)\s+that\b",
        "skeleton": "We find that + 从句",
        "note": "结果部分最直接的断言句式。find/found 的选择体现“研究发现”与“本文发现”的时态惯例。",
    },
    {
        "key": "results_indicate",
        "name": "Results indicate that…",
        "cat": "报告结果",
        "re": r"\b(?:results|findings|analyses|data|evidence)\s+(?:indicate|indicated|suggest|suggested|show|showed|reveal|revealed|point|pointed)\b",
        "skeleton": "Results {indicate} that + 从句",
        "note": "让结果而非作者成为主语，语气更客观。indicate/suggest 比 show 更留有余地。",
    },
    {
        "key": "consistent_with",
        "name": "Consistent with X, …",
        "cat": "解释讨论",
        "re": r"\b(?:consistent|in\s+line|in\s+keeping)\s+with\b",
        "skeleton": "Consistent with {prior work / our prediction}, + 从句",
        "note": "把本文结果放回文献脉络：与谁一致、与谁不一致，是讨论部分的核心动作。",
    },
    {
        "key": "as_predicted",
        "name": "As predicted, …",
        "cat": "报告结果",
        "re": r"\bas\s+(?:predicted|expected|hypothesized|hypothesised|anticipated)\b",
        "skeleton": "As {predicted}, + 从句",
        "note": "标记“假设得到支持”，同时暗示背后有理论预期。",
    },
    # --- interpretation ---------------------------------------------------
    {
        "key": "suggest_that",
        "name": "These findings suggest that…",
        "cat": "解释讨论",
        "re": r"\b(?:these|our|such|the)\s+(?:findings|results|data|analyses)\s+(?:suggest|suggests|indicate|indicates|imply|implies|point\s+to)\b",
        "skeleton": "These findings {suggest} that + 从句",
        "note": "从结果过渡到解释。suggest 是学术写作的“安全断言”，比 prove 更常见。",
    },
    {
        "key": "one_explanation",
        "name": "One possible explanation is that…",
        "cat": "解释讨论",
        "re": r"\bone\s+(?:possible|plausible|likely|alternative|obvious)\s+(?:explanation|interpretation|reason|account)\b",
        "skeleton": "One possible explanation is that + 从句",
        "note": "提出解释时先降调（possible/plausible），给后续竞争性解释留空间。",
    },
    {
        "key": "may_reflect",
        "name": "This may reflect…",
        "cat": "解释讨论",
        "re": r"\b(?:this|these|such)\s+(?:pattern|patterns|difference|differences|effect|effects)\s+(?:may|might|could)\s+(?:reflect|stem|arise|result)\b",
        "skeleton": "This pattern may reflect + 名词短语",
        "note": "情态动词 + reflect/stem from 是解释机制的委婉写法。",
    },
    {
        "key": "it_is_possible",
        "name": "It is possible that…",
        "cat": "解释讨论",
        "re": r"\bit\s+is\s+(?:possible|likely|plausible|conceivable)\s+that\b",
        "skeleton": "It is possible that + 从句",
        "note": "形式主语 + 形容词，弱化断言强度，常用于讨论替代解释。",
    },
    # --- stance / argument ------------------------------------------------
    {
        "key": "not_only_but",
        "name": "not only … but also …",
        "cat": "提出主张",
        "re": r"\bnot\s+only\b[^.]{0,120}?\bbut\s+also\b",
        "skeleton": "X is not only {A} but also {B}",
        "note": "递进强调。学术写作中常用来把贡献说成“双重”的。",
    },
    {
        "key": "rather_than",
        "name": "X rather than Y",
        "cat": "提出主张",
        "re": r"\brather\s+than\b",
        "skeleton": "{X} rather than {Y}",
        "note": "对比式定义：通过否定对立面来精确自己的立场。",
    },
    {
        "key": "in_contrast",
        "name": "In contrast to X, …",
        "cat": "让步转折",
        "re": r"\bin\s+contrast\s+to\b|\bby\s+contrast\b|\bin\s+comparison\b",
        "skeleton": "In contrast to {X}, {Y}",
        "note": "对照标记。注意 in contrast to + 名词，by contrast 单独作状语。",
    },
    {
        "key": "while_concession",
        "name": "While X, Y…",
        "cat": "让步转折",
        "re": r"\b(?:while|whilst|although|though|even\s+though|even\s+if)\b",
        "skeleton": "While {X}, {Y}",
        "note": "让步从句：先承认一面，再给出主句立场。学术写作中比 but 更正式。",
    },
    {
        "key": "despite",
        "name": "Despite X, …",
        "cat": "让步转折",
        "re": r"\b(?:despite|in\s+spite\s+of|notwithstanding)\b",
        "skeleton": "Despite {名词短语}, + 主句",
        "note": "despite 后接名词或动名词，不能接完整从句——这是中国学生的高频错点。",
    },
    {
        "key": "given_that",
        "name": "Given that…",
        "cat": "让步转折",
        "re": r"\b(?:given|considering)\s+that\b|\bgiven\s+the\b",
        "skeleton": "Given that + 从句, + 主句",
        "note": "把某个前提设为讨论条件，常用于推出合理预期。",
    },
    {
        "key": "to_the_extent",
        "name": "to the extent that…",
        "cat": "提出主张",
        "re": r"\bto\s+the\s+extent\s+that\b|\bthe\s+extent\s+to\s+which\b",
        "skeleton": "to the extent that + 从句",
        "note": "限定命题的适用范围，是高度学术化的“分寸感”表达。",
    },
    {
        "key": "associated_with",
        "name": "X is associated with Y",
        "cat": "报告结果",
        "re": r"\b(?:is|are|was|were)\s+(?:associated|correlated|linked|related)\s+with\b",
        "skeleton": "{X} is associated with {Y}",
        "note": "相关而非因果的标准表述。审稿人非常在意你是否越界说成 cause。",
    },
    {
        "key": "plays_role",
        "name": "X plays a crucial role in…",
        "cat": "提出主张",
        "re": r"\bplays?\s+(?:a|an)\s+(?:crucial|central|important|key|critical|significant|pivotal)\s+role\s+in\b",
        "skeleton": "{X} plays a {crucial} role in {Y}",
        "note": "强调重要性的万金油句式，注意 role 前形容词的层次：key < important < central < crucial。",
    },
    {
        "key": "taken_together",
        "name": "Taken together, …",
        "cat": "总结收束",
        "re": r"\b(?:taken\s+together|collectively|overall|in\s+sum)\b",
        "skeleton": "Taken together, these findings suggest that + 从句",
        "note": "把多条结果收束成一个结论，是讨论部分段落开头的常用信号词。",
    },
    {
        "key": "implications_for",
        "name": "These findings have implications for…",
        "cat": "总结收束",
        "re": r"\b(?:implications?)\s+(?:for|of)\b",
        "skeleton": "These findings have implications for {理论/实践}",
        "note": "从“发现”走向“意义”的枢纽，讨论部分收尾的常见落点。",
    },
    {
        "key": "limitation",
        "name": "A limitation of this study is…",
        "cat": "总结收束",
        "re": r"\b(?:a|one)\s+(?:key|major|notable|important|central)?\s*limitation\b|\blimitations?\s+of\s+(?:this|the|our)\b",
        "skeleton": "A limitation of this study is that + 从句",
        "note": "主动交代局限反而增强可信度；常与 future work should 搭配。",
    },
    {
        "key": "future_work",
        "name": "Future work should…",
        "cat": "总结收束",
        "re": r"\bfuture\s+(?:work|research|studies|investigations)\s+(?:should|could|might|will|needs?)\b",
        "skeleton": "Future {work} should + 动词",
        "note": "把局限转成议程，结尾的常规动作。",
    },
    {
        "key": "important_to_note",
        "name": "It is important to note that…",
        "cat": "提出主张",
        "re": r"\bit\s+is\s+(?:important|worth|necessary|useful|critical)\s+to\s+(?:note|distinguish|consider|emphasize|emphasise|mention)\b",
        "skeleton": "It is important to note that + 从句",
        "note": "提醒读者注意某个限定条件；用多了会显得啰嗦，一段最多一次。",
    },
    {
        "key": "refers_to",
        "name": "X refers to… / By X, we mean…",
        "cat": "定义概念",
        "re": r"\brefers?\s+to\b|\bis\s+defined\s+as\b|\bby\s+[\w\s]{2,30}\s+we\s+mean\b|\bwe\s+define\s+[\w\s]{2,30}\s+as\b",
        "skeleton": "By {X}, we mean {Y}",
        "note": "概念操作化。定义句的位置往往决定一整节的论证边界。",
    },
    {
        "key": "whether_or",
        "name": "whether … or …",
        "cat": "提出主张",
        "re": r"\bwhether\b[^.]{0,100}?\bor\b",
        "skeleton": "whether {X} or {Y}",
        "note": "把两种可能并列，常用于提出研究问题或替代解释。",
    },
]

# ---------------------------------------------------------------------------
# Connectives: surface form -> logical function
# ---------------------------------------------------------------------------
CONNECTIVES = [
    # cause / effect
    ("therefore", "因果", "因此（结论）"),
    ("thus", "因果", "因而（书面）"),
    ("hence", "因果", "因此（正式）"),
    ("consequently", "因果", "结果是"),
    ("as a result", "因果", "结果"),
    ("accordingly", "因果", "相应地"),
    ("because of", "因果", "因为（后接名词）"),
    ("due to", "因果", "由于"),
    ("owing to", "因果", "由于"),
    ("stem from", "因果", "源于"),
    ("give rise to", "因果", "引起"),
    ("account for", "因果", "解释；占"),
    ("this is because", "因果", "这是因为"),
    # contrast
    ("however", "转折", "然而"),
    ("nevertheless", "转折", "尽管如此"),
    ("nonetheless", "转折", "尽管如此"),
    ("in contrast", "对比", "相比之下"),
    ("by contrast", "对比", "相比之下"),
    ("conversely", "对比", "反过来说"),
    ("on the contrary", "对比", "恰恰相反"),
    ("whereas", "对比", "而（对比从句）"),
    ("while", "对比", "而；虽然"),
    ("yet", "转折", "然而"),
    ("still", "转折", "仍然；不过"),
    # addition
    ("moreover", "递进", "而且"),
    ("furthermore", "递进", "此外"),
    ("in addition", "递进", "此外"),
    ("additionally", "递进", "另外"),
    ("similarly", "递进", "同样地"),
    ("likewise", "递进", "同理"),
    ("equally important", "递进", "同样重要的是"),
    # concession
    ("although", "让步", "虽然"),
    ("though", "让步", "虽然"),
    ("even though", "让步", "尽管"),
    ("despite", "让步", "尽管（后接名词）"),
    ("in spite of", "让步", "尽管"),
    ("granted", "让步", "诚然"),
    ("admittedly", "让步", "诚然"),
    ("notwithstanding", "让步", "尽管"),
    # exemplification
    ("for example", "举例", "例如"),
    ("for instance", "举例", "例如"),
    ("such as", "举例", "例如"),
    ("namely", "举例", "即"),
    ("that is", "举例", "也就是说"),
    ("in particular", "举例", "尤其是"),
    ("specifically", "举例", "具体来说"),
    ("a case in point", "举例", "一个例子"),
    # summary
    ("in sum", "总结", "总之"),
    ("in short", "总结", "简言之"),
    ("overall", "总结", "总体而言"),
    ("taken together", "总结", "综合来看"),
    ("to sum up", "总结", "总结一下"),
    ("in conclusion", "总结", "总之"),
    # condition / scope
    ("provided that", "条件", "只要"),
    ("as long as", "条件", "只要"),
    ("unless", "条件", "除非"),
    ("insofar as", "条件", "就……而言"),
    ("to the extent that", "条件", "在……程度上"),
    ("given that", "条件", "考虑到"),
    # emphasis / stance
    ("indeed", "强调", "确实"),
    ("in fact", "强调", "事实上"),
    ("notably", "强调", "值得注意的是"),
    ("importantly", "强调", "重要的是"),
    ("crucially", "强调", "关键在于"),
    ("arguably", "强调", "可以说"),
    ("particularly", "强调", "尤其"),
]

# ---------------------------------------------------------------------------
# Verb + preposition combinations common in academic prose
# ---------------------------------------------------------------------------
VERB_PREPS = [
    ("account", "for"), ("adhere", "to"), ("allude", "to"), ("arise", "from"),
    ("attribute", "to"), ("bear", "on"), ("build", "on"), ("call", "for"),
    ("center", "on"), ("coincide", "with"), ("comply", "with"), ("conform", "to"),
    ("consist", "of"), ("converge", "on"), ("cope", "with"), ("correspond", "to"),
    ("depend", "on"), ("derive", "from"), ("deviate", "from"), ("differ", "from"),
    ("distinguish", "between"), ("draw", "on"), ("emerge", "from"), ("engage", "with"),
    ("enquire", "into"), ("inquire", "into"), ("hinge", "on"), ("impose", "on"),
    ("interfere", "with"), ("lead", "to"), ("lend", "itself"), ("opt", "for"),
    ("pertain", "to"), ("preside", "over"), ("prevent", "from"), ("proceed", "from"),
    ("rely", "on"), ("resort", "to"), ("result", "in"), ("result", "from"),
    ("stem", "from"), ("subscribe", "to"), ("succeed", "in"), ("suffer", "from"),
    ("tamper", "with"), ("translate", "into"), ("yield", "to"), ("abide", "by"),
    ("access", "to"), ("aim", "at"), ("allow", "for"), ("amount", "to"),
    ("apply", "to"), ("associate", "with"), ("attach", "to"), ("base", "on"),
    ("belong", "to"), ("benefit", "from"), ("cater", "to"), ("comment", "on"),
    ("compensate", "for"), ("compete", "with"), ("complement", "with"), ("comprise", "of"),
    ("conceive", "of"), ("concentrate", "on"), ("confer", "with"), ("confine", "to"),
    ("consent", "to"), ("contribute", "to"), ("cater", "for"), ("decide", "on"),
    ("discriminate", "between"), ("embark", "on"), ("exclude", "from"), ("expand", "on"),
    ("experiment", "with"), ("focus", "on"), ("implicate", "in"), ("indulge", "in"),
    ("insist", "on"), ("integrate", "into"), ("invest", "in"), ("participate", "in"),
    ("persist", "in"), ("pride", "on"), ("protest", "against"), ("react", "to"),
    ("refer", "to"), ("refrain", "from"), ("refute", "by"), ("relate", "to"),
    ("remain", "with"), ("reside", "in"), ("respond", "to"), ("rest", "on"),
    ("specialize", "in"), ("speculate", "on"), ("strive", "for"), ("subject", "to"),
    ("substitute", "for"), ("test", "for"), ("think", "of"), ("vote", "for"),
    ("warn", "against"), ("wonder", "about"), ("work", "on"),
]

# ---------------------------------------------------------------------------
# Academic adjectives worth noticing (used for adj + noun chunks)
# ---------------------------------------------------------------------------
ACADEMIC_ADJS = """
abstract abundant accessible accurate acute adequate adjacent adverse aesthetic ambiguous
analytic analytical annual apparent applicable arbitrary architectural artificial autonomous
available behavioral behavioural beneficial bidirectional biological brief broad causal central
cognitive coherent collaborative collective commercial comparable competitive complementary
complex comprehensive conceptual concurrent conditional conflicting consecutive considerable
consistent conspicuous constant constitutional contextual continuous conventional converging
critical crucial cumulative current decisive demographic dense dependent developmental
differential digital dimensional direct discrete distinct diverse dominant dramatic dual
dynamic ecological economic educational effective efficient elaborate empirical endogenous
enormous equivalent essential ethical evident evolutionary exact exogenous experimental
explicit extensive external extreme factual feasible federal final financial flexible formal
frequent functional fundamental gender general genetic geographic global gradual growing
heterogeneous hierarchical high historical holistic homogeneous human hypothetical identical
ideological immediate implicit important inadequate independent indirect individual industrial
inevitable influential inherent initial institutional integrated intellectual intense internal
intrinsic joint large-scale latent legal limited linear linguistic local long-term longitudinal
major marginal massive material maximum meaningful mechanical medical mental methodological
micro minimum minor moderate modern moral multiple national natural negative neural neutral
normative notable novel objective obvious occupational ongoing optimal organizational original
overall parallel partial particular perceived peripheral permanent persistent personal
phenomenological philosophical physical political positive potential practical precise
predictive predominant preliminary previous primary principal probable professional profound
progressive prominent proportional psychological quantitative radical random rapid rare
rational realistic reasonable recent regional regular relational relative relevant reliable
religious remarkable representative residential resource-rich robust rural scientific
secondary selective separate sequential severe significant similar simple simultaneous
situational social socioeconomic spatial specific stable standard statistical steady
strategic striking strong structural subsequent substantial subtle sufficient suitable
symbolic systematic technological temporal temporary theoretical total traditional
transferable typical ultimate uncertain underlying unexpected unique universal urban valid
variable vast verbal visible visual widespread
""".split()

# ---------------------------------------------------------------------------
# Stance vocabulary
# ---------------------------------------------------------------------------
HEDGES = """
may might could would can suggest suggests suggested seem seems seemed appear appears appeared
likely unlikely possible possibly potential potentially perhaps presumably arguably relatively
somewhat tend tends tended generally typically usually often sometimes approximately roughly
about partly largely to some extent in principle in general on average
""".split()

BOOSTERS = """
clearly certainly undoubtedly obviously definitely undoubtedly demonstrate demonstrates
demonstrated show shows showed prove proves proved must strongly substantial substantially
significantly significantly consistently robust robustly markedly sharply entirely always
never crucial essential critical striking remarkable key central fundamental
""".split()

REPORTING_VERBS = """
argue argues argued suggest suggests suggested show shows showed demonstrate demonstrates
demonstrated find finds found note notes noted observe observes observed propose proposes
proposed claim claims claimed contend contends contended indicate indicates indicated reveal
reveals revealed report reports reported conclude concludes concluded maintain maintains
assert asserts posit posits emphasize emphasizes emphasise emphasises highlight highlights
acknowledge acknowledges concede concedes speculate speculates
""".split()

# ---------------------------------------------------------------------------
# Rhetorical moves and their cue phrases
# ---------------------------------------------------------------------------
MOVES = {
    "background": {
        "label": "铺陈背景",
        "color": "#7c9cbf",
        "desc": "把读者带进话题：现象、共识、既有研究脉络。",
        "cues": [
            r"\bin\s+recent\s+years\b", r"\bhas\s+been\s+(?:widely|extensively|increasingly)\b",
            r"\ba\s+growing\s+(?:body|literature|number)\b", r"\bhas\s+received\s+(?:considerable|increasing|much)\b",
            r"\b(?:prior|previous|earlier)\s+(?:work|research|studies)\b", r"\bscholars\s+have\b",
            r"\bhistorically\b", r"\blong\s+been\b", r"\bwidely\s+(?:recognized|acknowledged)\b",
            r"\bincreasing\s+attention\b", r"\bcentral\s+to\b",
        ],
    },
    "gap": {
        "label": "指出空白",
        "color": "#c98b6b",
        "desc": "说明现有研究缺什么、错在哪、为何不够。",
        "cues": [
            r"\bhowever\b", r"\byet\b", r"\bremains?\s+(?:unclear|unknown|open)\b",
            r"\blittle\s+is\s+known\b", r"\bhas\s+not\s+been\b", r"\bhas\s+been\s+(?:largely\s+)?overlooked\b",
            r"\boverlooked\b", r"\bneglected\b", r"\black(?:s|ing)?\b", r"\bunexplored\b",
            r"\bno\s+study\s+has\b", r"\bless\s+is\s+known\b", r"\bunderstudied\b",
            r"\bchallenge\b", r"\bconflicting\b", r"\binconsistent\b",
        ],
    },
    "purpose": {
        "label": "提出目的",
        "color": "#6f9f7f",
        "desc": "本文要做什么：研究问题、假设、贡献。",
        "cues": [
            r"\bthis\s+(?:study|paper|article|research)\b", r"\bwe\s+(?:examine|investigate|test|argue|propose|ask)\b",
            r"\baims?\s+to\b", r"\bthe\s+goal\s+of\b", r"\bto\s+address\s+this\b",
            r"\bwe\s+hypothesi[sz]e\b", r"\bthe\s+present\s+study\b", r"\bin\s+this\s+(?:paper|article)\b",
            r"\bwe\s+report\b", r"\bour\s+contribution\b",
        ],
    },
    "method": {
        "label": "描述方法",
        "color": "#8a7fb0",
        "desc": "数据、样本、测量、分析策略。",
        "cues": [
            r"\bwe\s+(?:used|employed|collected|conducted|administered|recruited|analyzed|analysed)\b",
            r"\bdata\s+(?:were|was|come|comes)\b", r"\bparticipants\b", r"\bsample\b",
            r"\bmeasures?\b", r"\bprocedure\b", r"\bcoding\b", r"\bregression\b",
            r"\bquestionnaire\b", r"\binterviews?\b", r"\bexperiment\b", r"\bsurvey\b",
        ],
    },
    "result": {
        "label": "报告结果",
        "color": "#4f8f8f",
        "desc": "给出发现、效应、显著性、模式。",
        "cues": [
            r"\bwe\s+(?:find|found|observe|observed)\b", r"\bresults?\s+(?:show|showed|indicate|indicated)\b",
            r"\bfindings?\s+(?:show|showed|suggest|suggested|indicate)\b", r"\bsignificant(?:ly)?\b",
            r"\b(?:table|figure)\s+\d\b", r"\bin\s+line\s+with\b", r"\bas\s+predicted\b",
            r"\beffect\s+(?:of|size)\b", r"\bcorrelat(?:ed|ion)\b", r"\bhigher\s+than\b", r"\blower\s+than\b",
        ],
    },
    "interpretation": {
        "label": "解释发现",
        "color": "#b08a3e",
        "desc": "为什么会出现这个结果，机制是什么。",
        "cues": [
            r"\bsuggest(?:s|ed)?\s+that\b", r"\bimpl(?:y|ies|ied)\b", r"\binterpret\b",
            r"\bexplain(?:s|ed)?\b", r"\bmay\s+reflect\b", r"\bconsistent\s+with\b",
            r"\bone\s+(?:possible|plausible)\s+explanation\b", r"\bmechanism\b",
            r"\bthis\s+(?:pattern|difference|effect)\b", r"\bbecause\b",
        ],
    },
    "elaboration": {
        "label": "展开论证",
        "color": "#8b8b8b",
        "desc": "举例、界定、换一种说法，把上一句的判断说透。",
        "cues": [
            r"\bfor\s+example\b", r"\bfor\s+instance\b", r"\bin\s+other\s+words\b",
            r"\bthat\s+is\b", r"\bconsider\b", r"\bfirst\b", r"\bsecond\b", r"\bthird\b",
            r"\bfinally\b", r"\bthis\s+means\b", r"\bas\s+such\b", r"\bin\s+this\s+sense\b",
            r"\bmore\s+precisely\b", r"\bspecifically\b", r"\bit\s+follows\b",
        ],
    },
    "limitation": {
        "label": "交代局限",
        "color": "#a06a6a",
        "desc": "边界条件、替代解释、方法不足。",
        "cues": [
            r"\blimitation\b", r"\bcaveat\b", r"\bcannot\b", r"\bcaution\b",
            r"\bfuture\s+(?:work|research|studies)\b", r"\bgeneraliz", r"\bexternal\s+validity\b",
            r"\balternative\s+explanation\b", r"\bwe\s+acknowledge\b", r"\bnot\s+without\b",
        ],
    },
    "implication": {
        "label": "指出意义",
        "color": "#5f8a5f",
        "desc": "理论贡献、实践启示、政策含义。",
        "cues": [
            r"\bimplications?\b", r"\bcontribute\s+to\b", r"\bpractical\b", r"\bpolicy\b",
            r"\btheoretical\s+(?:contribution|implication)\b", r"\bsheds?\s+light\b",
            r"\bpaves?\s+the\s+way\b", r"\bfor\s+practitioners\b", r"\bapplication\b",
        ],
    },
    "conclusion": {
        "label": "收束总结",
        "color": "#777777",
        "desc": "把全文收成一个判断或行动建议。",
        "cues": [
            r"\bin\s+conclusion\b", r"\btaken\s+together\b", r"\boverall\b", r"\bin\s+sum\b",
            r"\bto\s+sum\s+up\b", r"\bwe\s+conclude\b", r"\bthis\s+article\s+has\b",
            r"\bcollectively\b", r"\bin\s+short\b",
        ],
    },
}

SECTION_MOVE_PRIOR = {
    "abstract": ["purpose", "result", "background", "gap", "method", "implication"],
    "introduction": ["background", "gap", "purpose"],
    "related": ["background", "gap"],
    "theory": ["purpose", "elaboration", "background"],
    "method": ["method", "purpose"],
    "results": ["result", "interpretation"],
    "discussion": ["interpretation", "result", "limitation", "implication"],
    "conclusion": ["conclusion", "limitation", "implication"],
    "body": ["elaboration", "background", "interpretation"],
}
