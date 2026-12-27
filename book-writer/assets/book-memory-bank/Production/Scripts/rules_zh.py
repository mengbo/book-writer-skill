#!/usr/bin/env python3
"""Chinese prose-audit rules for Book Tools. Standard library only.

Rules are data: id, category, title, pattern, scope, limit (allowed hits per 10,000
Han characters), severity (high -> FIX, medium/low -> REVIEW), optional position
("end" = the last three paragraphs), optional genres (per-genre limit), optional ban
(literal phrases that also count as hits), fix (Chinese advice), and match / nomatch
examples that the test suite checks against the engine.

Adapted from the MIT-licensed renwei project (MAXCUK/renwei,
skills/renwei-deai/data/rules.json, Copyright (c) 2026 mol) under the terms in
book-writer/THIRD_PARTY_NOTICES.md. Rules whose source is "human-writing" are adapted
from KKKKhazix/human-writing (MIT, Copyright (c) 2026 Human Writing Skill contributors);
rules whose source is "book-writer" are original.

Two sets of limits are kept for adapted rules: "webnovel" is renwei's original
threshold (calibrated for Chinese web fiction), while "limit" is the default for
book-length prose after calibrating against tests/corpus/zh/ (see
docs/zh/calibration.md). Thresholds are provisional.
"""

import re
import statistics

import textstats

CATEGORY_NAMES = {'cliche': '套话词组',
 'structure': '句式套路',
 'telling': '心理直述',
 'sublimation': '升华说教',
 'dialogue': '对话腔调',
 'modifier': '修饰堆叠',
 'connector': '连接词',
 'residue': 'AI 残留',
 'custom': '自定义禁用词',
 'rhythm': '节奏'}

RULES = [

    {
        'id': 'cliche.mouth-arc',
        'category': 'cliche',
        'title': '嘴角弧度',
        'pattern': '嘴角[^，。！？；\\n]{0,6}?(?:一抹|一丝|一道|一个|淡淡的|浅浅的)[^，。！？；\\n]{0,8}?(?:弧度|笑意|笑容|冷笑|浅笑|微笑)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['嘴角勾起一抹', '嘴角扬起一抹', '勾起一抹弧度', '嘴角噙着一丝'],
        'fix': '别描述表情的形状。写他为什么笑，或者换成一个动作、一句话。',
        'match': ['他嘴角勾起一抹意味深长的弧度。', '她嘴角噙着一丝笑意', '嘴角扬起一个好看的弧度'],
        'nomatch': ['他咧开嘴笑了。', '嘴角破了，渗出一点血。', '嘴角有一个小伤口。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.mouth-up',
        'category': 'cliche',
        'title': '嘴角上扬',
        'pattern': '嘴角(?:微微|轻轻|不自觉地|忍不住|不由得|微不可察地)?(?:上扬|上翘|勾起|扬起|翘起|一勾|一扬|一弯|弯起)',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '偶尔用可以，多了就成了表情包。换成眼睛、手、一句话的反应，或者干脆不写。',
        'match': ['他嘴角微微上扬。', '嘴角一勾'],
        'nomatch': ['嘴角破了。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.eye-flash',
        'category': 'cliche',
        'title': '眼中闪过一丝',
        'pattern': '(?:眼底|眼中|眼里|眼内|眼神|眼眸|眸子|眸中|眸底|眸里|眸光|目光|瞳孔|瞳仁)(?:中|里|深处)?(?:闪过|划过|掠过|浮现出?|涌起|泛起|闪烁着|透出|流露出)(?:了)?(?:一丝|一抹|一道|一缕|一点|几分)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['眼中闪过一丝', '眼底闪过一丝', '眸中闪过一丝', '眼中闪过一抹', '眼底掠过一丝'],
        'fix': '情绪不会在眼睛里“闪过”。写这个人接下来做了什么，读者自然看得出他的情绪。',
        'match': ['他眼中闪过一丝惊讶。', '她眸子里掠过一抹寒意', '目光中透出几分疲惫'],
        'nomatch': ['眼前闪过一道白光。', '他眯起眼睛。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.imperceptible',
        'category': 'cliche',
        'title': '不易察觉',
        'pattern': '不易(?:察觉|觉察|发觉)|微不可(?:察|查|见)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['不易察觉', '微不可察'],
        'fix': '既然不易察觉，视角人物是怎么看出来的？要么删掉，要么写出他凭什么看出来。',
        'match': ['一丝不易察觉的笑意', '她微不可察地点了点头'],
        'nomatch': ['没人察觉。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.warm-current',
        'category': 'cliche',
        'title': '一股暖流',
        'pattern': '(?:一股|一阵)暖流|暖流(?:涌上|涌入|涌遍|流遍|淌过|划过|涌过)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['一股暖流', '暖流涌上心头'],
        'fix': '“暖流”是被用烂的感动。写出让他心软的那个具体东西：一碗没凉的饭、一句笨拙的话。',
        'match': ['一股暖流涌上心头', '心里一阵暖流'],
        'nomatch': ['北上的暖流让港口终年不冻。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.heart-jolt',
        'category': 'cliche',
        'title': '心头一紧',
        'pattern': '(?:心中|心头|心里|心底|心下|心口)(?:猛地|猛然|不由得|不禁|微微|蓦地|陡然|顿时)?一(?:紧|颤|震|动|沉|酸|暖|软|凛|惊|跳|揪|空|凉|滞)',
        'scope': 'all',
        'limit': 3,
        'webnovel': 3,
        'severity': 'medium',
        'fix': '换成身体或行动上的反应（手停住了、话说到一半），或者让情绪落在下一句的选择里。',
        'match': ['他心头一紧。', '心中猛地一沉'],
        'nomatch': ['心里一直惦记着那件事。', '心里一片空白。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.emotion-idiom',
        'category': 'cliche',
        'title': '情绪成语',
        'pattern': '五味杂陈|百感交集|心乱如麻|思绪万千|心潮澎湃|感慨万千|心如刀绞|心如刀割|心如死灰|如释重负|心有余悸|喜出望外|不寒而栗|热泪盈眶|泪流满面|欣喜若狂|怒不可遏|惊愕万分|难以置信',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'genres': {'gufeng': 5},
        'fix': '成语把情绪打了包，读者拆不开。写出触发情绪的那个具体东西，让读者自己有感觉。',
        'match': ['他心里五味杂陈。', '她热泪盈眶。'],
        'nomatch': ['他眼眶有点热。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.breath',
        'category': 'cliche',
        'title': '深吸一口气',
        'pattern': '深吸(?:了)?一口气|深深(?:地)?吸了一口气|长舒(?:了)?一口气|长出(?:了)?一口气|倒吸(?:了)?一口(?:凉气|冷气)|吐出(?:了)?一口浊气|松了(?:一)?口气',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'genres': {'rexue': 4},
        'ban': ['深吸一口气', '倒吸一口凉气', '吐出一口浊气'],
        'fix': '呼吸是最廉价的情绪标签。删掉它看句子是否照样成立；成立就别留。',
        'match': ['他深吸一口气，推开了门。', '众人倒吸一口凉气。', '她松了口气。'],
        'nomatch': ['他吸了口烟。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.pupil',
        'category': 'cliche',
        'title': '瞳孔骤缩',
        'pattern': '瞳孔(?:骤然|猛地|猛然|微微|骤|陡然|蓦地|剧烈)?(?:一)?(?:缩|收缩|紧缩|放大|地震)',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'genres': {'rexue': 3},
        'fix': '瞳孔是作者够不着人物内心时的替身。写他接下来的动作，比写瞳孔更有冲击力。',
        'match': ['他瞳孔骤缩。', '瞳孔猛地一缩'],
        'nomatch': ['医生检查了他的瞳孔反射。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.frozen-time',
        'category': 'cliche',
        'title': '空气凝固',
        'pattern': '空气(?:仿佛|似乎|像是|好像|顿时|瞬间|一下子){0,2}(?:凝固|凝滞|凝结|冻结)|时间(?:仿佛|似乎|好像|像是)(?:在这一刻)?(?:静止|凝固|停止|停滞|停住)|(?:仿佛|好像|像是|似乎)过了(?:一个世纪|一万年|很久很久)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['空气仿佛凝固', '空气瞬间凝固', '时间仿佛静止', '仿佛过了一个世纪'],
        'fix': '安静不用宣布。写安静里能听见的那个声音，或者谁先动了。',
        'match': ['空气仿佛凝固了。', '时间仿佛在这一刻静止', '仿佛过了一个世纪'],
        'nomatch': ['空气里有股焦味。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.heartbeat',
        'category': 'cliche',
        'title': '心跳漏拍',
        'pattern': '心(?:跳|脏)(?:都)?(?:漏了|漏跳了|停了|慢了)(?:一|半)拍',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['心跳漏了一拍'],
        'fix': '这是言情模板句。写她具体做错了什么小事：拿反了杯子、忘了自己要说什么。',
        'match': ['她心跳漏了一拍。'],
        'nomatch': ['她的心跳很快。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.a-trace-of',
        'category': 'cliche',
        'title': '一丝/一抹+情绪',
        'pattern': '(?:一丝|一抹|一缕)(?:[\\u4e00-\\u9fff]{1,4}的)?(?:笑意|苦笑|冷意|寒意|暖意|落寞|疲惫|无奈|担忧|欣慰|复杂|异样|狡黠|玩味|戏谑|迷茫|决绝|坚定|温柔|愧疚|不安|期待|失落|恐惧|慌乱|嘲讽|讥讽|阴霾|光芒|希望|怒意|杀意|冷笑|心疼|悲伤|忧伤|惆怅|不舍|动容|歉意|好奇|紧张)',
        'scope': 'all',
        'limit': 3,
        'webnovel': 3,
        'severity': 'medium',
        'fix': '“一丝”“一抹”是 AI 最爱的量词。情绪要么值得写清楚，要么不写。',
        'match': ['他脸上带着一丝无奈。', '一抹淡淡的忧伤'],
        'nomatch': ['他做事一丝不苟。', '一缕头发垂下来。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.meaningful',
        'category': 'cliche',
        'title': '意味深长',
        'pattern': '意味深长|若有所思|饶有兴[致趣味]|似笑非笑|不置可否|耐人寻味|一脸玩味|颇为玩味|眼神玩味|高深莫测',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '“意味深长”是作者替读者下结论。写出那个眼神之后发生了什么，读者自然知道它有深意。',
        'match': ['他意味深长地看了她一眼。'],
        'nomatch': ['他看了她一眼。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.voice',
        'category': 'cliche',
        'title': '声音套话',
        'pattern': '富有磁性的(?:声音|嗓音)|(?:声音|嗓音)(?:低沉|沙哑|清冷|温柔|冰冷|淡漠)而(?:富有磁性|充满[\\u4e00-\\u9fff]{1,4}|坚定|有力|温柔|沙哑)|(?:声音|嗓音|语气)(?:里|中)?带着(?:一丝|一抹|几分|些许)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['富有磁性的声音', '低沉而富有磁性'],
        'fix': '让台词内容本身带出语气。实在要写声音，写一个具体的特征：带着鼻音、说到一半咳了一声。',
        'match': ['他用富有磁性的声音说', '声音低沉而富有磁性', '语气中带着一丝不满'],
        'nomatch': ['他嗓子哑了。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.murmur',
        'category': 'cliche',
        'title': '喃喃自语',
        'pattern': '喃喃(?:自语|地说|道|低语)|(?:低声|轻声)呢喃|呢喃(?:着|道)',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '写他具体嘀咕了什么，或者这句话是对谁、对什么说的。',
        'match': ['他喃喃自语。', '她低声呢喃'],
        'nomatch': ['他小声说了句什么。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.freeze',
        'category': 'cliche',
        'title': '身体一僵',
        'pattern': '(?:身体|身子|浑身|全身|身形|动作|脚步|背脊|后背)(?:猛地|微微|不由得|蓦地|陡然|顿时)?一(?:僵|顿|滞|震|颤|凛)',
        'scope': 'all',
        'limit': 3,
        'webnovel': 3,
        'severity': 'medium',
        'fix': '“一僵”“一顿”用多了像慢动作回放。写他停下来之后做了什么。',
        'match': ['她身体一僵。', '脚步一顿'],
        'nomatch': ['他浑身一身汗。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.firm-gaze',
        'category': 'cliche',
        'title': '眼神坚定',
        'pattern': '(?:眼神|目光|眼中|眼里|眸子|眸中)(?:里|中)?(?:充满了?|透着|透出|满是|写满了?|闪烁着)?(?:坚定|决绝|坚毅|不屈)(?:的光芒)?|(?:坚定|决绝|坚毅)的(?:目光|眼神|光芒)',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '坚定是结论。写他做了什么让人看出他不会退：一个动作、一个放弃、一句很短的话。',
        'match': ['他的眼神坚定。', '眼中充满了坚定', '用坚定的目光看着她'],
        'nomatch': ['他没有回头。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.radiance',
        'category': 'cliche',
        'title': '光芒套话',
        'pattern': '熠熠生辉|璀璨夺目|光芒万丈|(?:散发|闪烁|绽放|迸发)(?:出|着)(?:[\\u4e00-\\u9fff]{1,6}的)?光芒',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'genres': {'gufeng': 4, 'rexue': 3},
        'fix': '“光芒”撑不起画面。写光照在什么上、是什么颜色、谁被晃了眼。',
        'match': ['眼中闪烁着希望的光芒', '宝剑熠熠生辉'],
        'nomatch': ['灯光照在桌面上。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.time-passes',
        'category': 'cliche',
        'title': '不知过了多久',
        'pattern': '不知(?:道)?过了多久|良久[，,]|良久(?:之后|以后|才)|半晌[，,]|半晌(?:之后|以后|才)|时间(?:一分一秒|缓缓|悄然|慢慢|静静)(?:地)?(?:流逝|过去)',
        'scope': 'all',
        'limit': 3,
        'webnovel': 2,
        'severity': 'low',
        'fix': '时间流逝可以直接跳过：空一行，从下一个动作开始。',
        'match': ['不知过了多久，', '良久，他才开口。', '时间缓缓流逝。'],
        'nomatch': ['过了十分钟，'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.silence',
        'category': 'cliche',
        'title': '沉默片刻',
        'pattern': '沉默(?:了)?(?:片刻|良久|一会儿?|几秒(?:钟)?|许久)|(?:一阵|短暂的|长久的|死一般的)(?:沉默|寂静)',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '沉默不用宣布。让沉默里有个具体的东西：钟声、谁先移开了目光、杯里的茶凉了。',
        'match': ['他沉默了片刻。', '一阵沉默。', '死一般的寂静'],
        'nomatch': ['他没说话，低头剥橘子。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.smile',
        'category': 'cliche',
        'title': '微微一笑',
        'pattern': '(?:微微|淡淡|轻轻|浅浅|温和地|无奈地)(?:一)?笑|轻笑(?:一声|道|着)|笑了笑',
        'scope': 'all',
        'limit': 3,
        'webnovel': 3,
        'severity': 'low',
        'fix': '笑得太多就没人在笑了。留给真正好笑或真正难受的时候。',
        'match': ['她微微一笑。', '他轻笑一声'],
        'nomatch': ['他笑出声来。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.air-smell',
        'category': 'cliche',
        'title': '空气中弥漫着',
        'pattern': '空气(?:中|里)(?:弥漫|充斥|飘荡|夹杂)着',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '写那股味道具体是什么、从哪来、谁先闻到，而不是宣布它弥漫。',
        'match': ['空气中弥漫着血腥味。'],
        'nomatch': ['屋里一股霉味。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.weather-opening',
        'category': 'cliche',
        'title': '天气套话',
        'pattern': '夜色如墨|夜凉如水|月光如水|月色如水|月光如银|阳光明媚|万里无云|晴空万里|乌云密布|细雨绵绵|寒风凛冽',
        'scope': 'all',
        'limit': 2,
        'webnovel': 1,
        'severity': 'medium',
        'ban': ['夜色如墨', '月光如水'],
        'fix': '现成的天气词谁都能写。真要写天气，写这个地方才有的那一种：县城夜里的狗叫、带柴油味的风。',
        'match': ['夜色如墨，走廊里空无一人。'],
        'nomatch': ['夜里下了点雨，地上湿着。'],
        'source': 'renwei',
    },
    {
        'id': 'cliche.complex-emotion',
        'category': 'cliche',
        'title': '复杂的情绪',
        'pattern': '(?:复杂|说不清道不明|难以言喻|难以名状|莫名)的(?:情绪|情感|感觉|心情|滋味|神色|眼神)|说不出(?:是什么|来的)?滋味',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '说“复杂”等于没说。把它拆开：他同时想要什么、又怕什么？挑最重的那一样写。',
        'match': ['一种复杂的情绪', '心里说不出是什么滋味'],
        'nomatch': ['这事很复杂。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.not-but',
        'category': 'structure',
        'title': '不是X，而是Y',
        'pattern': '不(?:是|再是|只是|仅仅是|单单是|仅是)[^，。！？；\\n]{1,24}[，,；]\\s*而(?:是|只是|仅仅是)',
        'scope': 'narration',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '先否定再肯定，是在跟一个不存在的人辩论。直接写 Y，或者让人物用行动表现出“不是 X”。',
        'match': ['这不是结束，而是开始。', '他不再是那个少年，而是一家之主。'],
        'nomatch': ['“不是我，而是他！”', '这不是他的错。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.not-but-loose',
        'category': 'structure',
        'title': '不是X，是Y',
        'pattern': '(?<!是)不是[^，。！？；“”\\n]{1,16}[，,]\\s*(?:这|那|它|他|她|我|而)?是[^，。！？；\\n]{1,16}',
        'scope': 'all',
        'limit': 3,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '偶尔用很自然，频繁出现就成了 AI 的标志句式。能直接说的就直接说。',
        'match': ['他要的不是钱，是一个说法。'],
        'nomatch': ['“你是不是傻？”', '这不是他的错。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.rather-than',
        'category': 'structure',
        'title': '与其说X不如说Y',
        'pattern': '与其说[^。！？\\n]{1,30}?(?:不如说|倒不如说|还不如说)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '这是在给情绪下定义。直接写让读者感到 Y 的那个场面。',
        'match': ['与其说是愤怒，不如说是失望。'],
        'nomatch': ['与其在这等，不如回去睡觉。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.not-only-but',
        'category': 'structure',
        'title': '不仅是X，更是Y',
        'pattern': '不(?:仅|只|单)(?:仅)?是[^。！？\\n]{1,24}?[，,]\\s*(?:更|也|还)是',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '层层拔高是演讲稿的写法。说清楚眼前这一层就够了。',
        'match': ['这不仅是一场比赛，更是一次救赎。'],
        'nomatch': ['他不仅会做饭，还会修车。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.so-called',
        'category': 'structure',
        'title': '所谓X不过是Y',
        'pattern': '所谓的?[^，。！？；\\n]{1,12}[，,]\\s*(?:不过|只不过|无非|也不过)(?:是|就是)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '伪金句。叙述里不要下这种总结；真要说，交给一个有理由这么想的人物，用他的口吻说。',
        'match': ['所谓的江湖，不过是人情世故。'],
        'nomatch': ['所谓的规矩，他一条也没记住。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.once-never',
        'category': 'structure',
        'title': '有些X一旦Y就再也',
        'pattern': '有些[^，。！？；\\n]{1,12}[，,]\\s*一旦[^。！？\\n]{1,20}?(?:就|便)(?:再也|永远)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '伪金句。删掉，让前面的情节自己说明失去了什么。',
        'match': ['有些东西，一旦失去，就再也回不来了。'],
        'nomatch': ['有些人一喝酒就脸红。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.true-x',
        'category': 'structure',
        'title': '真正的强大',
        'pattern': '真正的(?:强大|勇气|成长|自由|爱|力量|孤独|勇敢|英雄|意义|强者|幸福|胜利)',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '这是在给读者上课。把道理藏回情节里，让读者自己得出。',
        'match': ['真正的强大，是学会放下。'],
        'nomatch': ['真正的凶手另有其人。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.self-qa',
        'category': 'structure',
        'title': '自问自答',
        'pattern': '[^。！？\\n]{2,20}[？?]\\s*(?:因为|答案(?:是|很简单)|很简单[，,。：:]|原因(?:很简单|只有一个))',
        'scope': 'narration',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '自己提问自己回答像讲课。让问题悬着，或者用后面的情节回答。',
        'match': ['他为什么要回来？因为他放不下。', '为什么是他？答案很简单。'],
        'nomatch': ['“你为什么回来？”“因为我饿了。”'],
        'source': 'renwei',
    },
    {
        'id': 'structure.triple-repeat',
        'category': 'structure',
        'title': '三连排比',
        'pattern': '(?:^|[，。；！？：])\\s*(?:[他她我你它]们?)?([\\u4e00-\\u9fff]{1,2})[^，。；！？\\n]{1,10}[，、；]\\s*\\1[^，。；！？\\n]{1,10}[，、；]\\s*\\1[^，。；！？\\n]{1,10}',
        'scope': 'all',
        'limit': 6,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '三连排比是 AI 的节奏癖。留最有力的一项，或者打乱成长短不一的句子。',
        'match': ['有愤怒，有不甘，有委屈。', '想起母亲，想起老屋，想起那条河。', '他想起了父亲，想起了老屋，想起了那条河。'],
        'nomatch': ['他推开门，屋里没人，灯还亮着。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.idiom-stack',
        'category': 'structure',
        'title': '四字词堆叠',
        'pattern': '(?:^|[，。；！？：])(?:(?:(?![了着过的地得他她我你它们把被在就都也还又])[\\u4e00-\\u9fff]){4}[，、]){2,}(?:(?![了着过的地得他她我你它们把被在就都也还又])[\\u4e00-\\u9fff]){4}(?=[，。；！？、]|$)',
        'scope': 'all',
        'limit': 11,
        'webnovel': 2,
        'severity': 'medium',
        'genres': {'gufeng': 6},
        'fix': '一串四字词读着顺，但什么也没看见。换成一个具体的画面。',
        'match': ['风和日丽，鸟语花香，万物复苏。'],
        'nomatch': ['他走过去，把门关上，坐回床边。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.as-time-passes',
        'category': 'structure',
        'title': '随着……的推移',
        'pattern': '随着时间的(?:推移|流逝)|随着[^，。！？；\\n]{1,12}的(?:深入|推进|临近|流逝|到来|加剧|增加|逼近|展开)',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'low',
        'fix': '“随着……”是报告腔。直接写变化后的样子，或者给一个具体的时间点。',
        'match': ['随着时间的推移，', '随着夜色的临近，'],
        'nomatch': ['天黑以后，'],
        'source': 'renwei',
    },
    {
        'id': 'structure.under-the',
        'category': 'structure',
        'title': '在……的照耀下',
        'pattern': '在[^，。！？；\\n]{1,10}的(?:照耀|映衬|衬托|注视|笼罩|映照|照射|陪伴|带领|驱使)下',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'low',
        'fix': '这是作文腔的状语。把主语提前，直接写光照在了哪里、谁在看。',
        'match': ['在月光的照耀下，'],
        'nomatch': ['月光照在窗台上。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.simile-density',
        'category': 'structure',
        'title': '比喻词过密',
        'pattern': '仿佛|宛如|犹如|宛若|恍若|好似|恍如|如同',
        'scope': 'all',
        'limit': 18,
        'webnovel': 5,
        'severity': 'low',
        'genres': {'gufeng': 8},
        'fix': '比喻多了，每一个都不值钱。留最准的那个，比喻要从视角人物自己的生活里取材。',
        'match': ['他的声音仿佛来自远方。'],
        'nomatch': ['他的声音很远。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.dash',
        'category': 'structure',
        'title': '破折号',
        'pattern': '——',
        'scope': 'all',
        'limit': 29,
        'webnovel': 6,
        'severity': 'low',
        'fix': '破折号是模型的标点癖。能换成逗号、句号，或者拆成两句的就换掉。',
        'match': ['他停下来——又走了。'],
        'nomatch': ['他停下来，又走了。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.all-this',
        'category': 'structure',
        'title': '这一切',
        'pattern': '这一切(?:都|的一切|仿佛|似乎|只是|才|终将|让|使)',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '“这一切”是在打包总结。删掉总结句，前面的事读者已经看见了。',
        'match': ['这一切都让他感到疲惫。'],
        'nomatch': ['这件事让他很累。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.like-or-like',
        'category': 'structure',
        'title': '像是……又像是',
        'pattern': '(?:像是|仿佛|似乎)[^。！？\\n]{1,20}?[，,]?\\s*又(?:像是|仿佛|似乎)',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '作者自己拿不准，就别让读者猜。选一个，写准。',
        'match': ['像是叹息，又像是自嘲。'],
        'nomatch': ['他叹了口气。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.no-no-only',
        'category': 'structure',
        'title': '没有X没有Y只有Z',
        'pattern': '没有[^，。！？；\\n]{1,10}[，,]\\s*(?:也)?没有[^，。！？；\\n]{1,10}[，,]\\s*(?:只有|唯有|只剩下?)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '先排除再给答案，是 AI 最爱的煽情句式。直接写那个“只有”的东西。',
        'match': ['没有哭喊，没有求饶，只有沉默。'],
        'nomatch': ['没有人来，他就自己走了。'],
        'source': 'renwei',
    },
    {
        'id': 'structure.personify',
        'category': 'structure',
        'title': '仿佛在诉说',
        'pattern': '(?:仿佛|似乎|好像|像是)在(?:无声地)?(?:诉说|讲述|低语|述说|见证|叹息)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['仿佛在诉说', '仿佛在诉说着'],
        'fix': '“仿佛在诉说”是把作者的解读硬塞给物件或眼神。写它具体的样子：哪里磨亮了、缺了哪一角、眼睛看着哪儿，让读者自己读出意思。',
        'match': ['老树仿佛在诉说着岁月的沧桑。'],
        'nomatch': ['老树的皮裂开了。'],
        'source': 'renwei',
    },
    {
        'id': 'telling.felt-emotion',
        'category': 'telling',
        'title': '感到+情绪',
        'pattern': '(?:感到|感觉到?|觉得)(?:了)?(?:(?:一阵|一股|一丝|无比|非常|十分|很|有些|有点|莫名|前所未有|深深)(?:地|的)?){0,2}(?:愤怒|悲伤|难过|开心|高兴|紧张|害怕|恐惧|不安|愧疚|内疚|震惊|欣慰|失落|孤独|绝望|兴奋|激动|委屈|心疼|烦躁|焦虑|迷茫|温暖|幸福|甜蜜|羞耻|尴尬|无助|无力|心酸|痛苦|惊讶|疑惑|好奇)',
        'scope': 'narration',
        'limit': 3,
        'webnovel': 3,
        'severity': 'medium',
        'fix': '把“他感到 X”换成让读者感到 X 的东西：一个动作、一个看见的细节、一句没说完的话。',
        'match': ['他感到一阵悲伤。', '她觉得很委屈。', '他感到一阵莫名的不安。'],
        'nomatch': ['他觉得这事不对。', '“我觉得很委屈。”'],
        'source': 'renwei',
    },
    {
        'id': 'telling.heart-filled',
        'category': 'telling',
        'title': '心中充满了',
        'pattern': '(?:心中|心里|内心|心底|胸中|胸口|心头)(?:深处)?(?:充满了?|充斥着|满是|涌起|涌上|升起|泛起)',
        'scope': 'narration',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '情绪不是灌进容器的液体。写它让人做了什么，或者让他看错了什么。',
        'match': ['他心中充满了愤怒。', '心头涌起一阵酸楚'],
        'nomatch': ['他心里有数。'],
        'source': 'renwei',
    },
    {
        'id': 'telling.unprecedented',
        'category': 'telling',
        'title': '前所未有的感觉',
        'pattern': '(?:前所未有|从未有过|难以言喻|说不清道不明|难以名状|无法言说|无以言表)的',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '越说“说不清”，越显得作者没想清楚。想清楚它像什么、从哪来，再写一句准的。',
        'match': ['一种前所未有的感觉', '难以言喻的疲惫'],
        'nomatch': ['从没见过这么大的雪。'],
        'source': 'renwei',
    },
    {
        'id': 'telling.inner-depth',
        'category': 'telling',
        'title': '内心深处',
        'pattern': '(?:内心|灵魂|心灵|心底)(?:的)?(?:最)?深处',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '“内心深处”是空间比喻的套话。直接写那个念头本身。',
        'match': ['在他内心深处，', '灵魂深处的恐惧'],
        'nomatch': ['他心里清楚。'],
        'source': 'renwei',
    },
    {
        'id': 'telling.epiphany',
        'category': 'telling',
        'title': '终于明白',
        'pattern': '(?:终于|忽然|突然|这才|瞬间|猛然|一下子|恍然)(?:明白|意识到|懂得|理解|领悟|醒悟)',
        'scope': 'narration',
        'limit': 2,
        'webnovel': 2,
        'severity': 'medium',
        'fix': '顿悟句是作者跳出来解释。让人物带着新认识去做下一件事，读者就懂了。',
        'match': ['他终于明白了。', '她这才意识到'],
        'nomatch': ['他明白了她的意思。'],
        'source': 'renwei',
    },
    {
        'id': 'telling.rush-to-heart',
        'category': 'telling',
        'title': '涌上心头',
        'pattern': '(?:涌|浮|袭|漫)上(?:了)?(?:[\\u4e00-\\u9fff]{1,2}的)?心头',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '情绪“涌上心头”是作文腔。写触发它的那个东西就够了。',
        'match': ['一股悲伤涌上心头', '往事浮上心头'],
        'nomatch': ['他想起了那件事。'],
        'source': 'renwei',
    },
    {
        'id': 'sublimation.beginning',
        'category': 'sublimation',
        'title': '这只是开始',
        'pattern': '(?:这|一切)[，,]?\\s*(?:才|只是|仅仅是|不过是)(?:刚刚)?(?:开始|起点|序幕|第一步)|(?:新的|全新的)(?:篇章|旅程|征程)|故事(?:才刚刚|还远没有|远未)(?:开始|结束)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['新的篇章', '一切才刚刚开始', '这只是开始'],
        'fix': '预告式结尾替读者做了期待。停在一个具体的动作或画面上。',
        'match': ['而这，只是开始。', '一切才刚刚开始', '新的篇章即将开启。'],
        'nomatch': ['他从开头读起。'],
        'source': 'renwei',
    },
    {
        'id': 'sublimation.fate-gear',
        'category': 'sublimation',
        'title': '命运的齿轮',
        'pattern': '命运的齿轮|齿轮(?:开始|缓缓|悄然|已经)(?:转动|运转)|命运的(?:安排|捉弄|馈赠|丝线)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['命运的齿轮'],
        'fix': '“命运”是作者在场外解说。让角色的选择本身推动故事。',
        'match': ['命运的齿轮开始转动。'],
        'nomatch': ['他算了一卦，下下签。'],
        'source': 'renwei',
    },
    {
        'id': 'sublimation.narrator-foreshadow',
        'category': 'sublimation',
        'title': '他不知道的是',
        'pattern': '(?:并|都)?不知道的是(?!什么|谁|哪)|殊不知|(?:这|这一切)(?:才|只)是冰山一角|一场(?:风暴|阴谋|危机|浩劫)(?:正在|即将|悄然)(?:酝酿|来临|降临|逼近)',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'ban': ['不知道的是', '一场风暴正在酝酿'],
        'fix': '叙述者跳出来剧透，会把悬念说破。把伏笔埋进细节里，让读者自己起疑。',
        'match': ['他不知道的是，门外有人。', '陈默不知道的是，', '一场风暴正在酝酿。'],
        'nomatch': ['他不知道门外有人。'],
        'source': 'renwei',
    },
    {
        'id': 'sublimation.maybe-this-is',
        'category': 'sublimation',
        'title': '或许这就是……',
        'pattern': '(?:或许|也许|大概)[，,]?\\s*这(?:就|便)是[^。！？\\n]{0,12}|这(?:就|便)是(?:[^，。！？\\n]{0,8}的)?(?:意义|代价|答案|真谛|人生|成长|生活|命运)',
        'scope': 'narration',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '这是在替读者总结意义。删掉这一句，前面写得好，读者自己会懂。',
        'match': ['或许，这就是成长吧。', '这就是命运。'],
        'nomatch': ['“这就是你说的地方？”'],
        'source': 'renwei',
    },
    {
        'id': 'sublimation.grand-words',
        'category': 'sublimation',
        'title': '宏大抽象词',
        'pattern': '交织(?:在一起|成|着)|编织(?:出|成|着)|宿命|救赎|羁绊|信念的力量|希望的种子|照亮(?:了)?(?:前行|前进|未来)的(?:路|道路|方向)|心灵的(?:窗户|港湾|深处)|灵魂的(?:深处|颤栗|共鸣)|生命的(?:意义|真谛|赞歌)|岁月的(?:沧桑|痕迹|长河)|时光的(?:长河|流逝)',
        'scope': 'all',
        'limit': 3,
        'webnovel': 3,
        'severity': 'medium',
        'genres': {'gufeng': 6, 'rexue': 5},
        'fix': '大词撑不起画面。换成这个世界、这个人物身上一样具体的东西。',
        'match': ['他们的命运交织在一起。', '岁月的沧桑'],
        'nomatch': ['他们在一个车间干了十年。'],
        'source': 'renwei',
    },
    {
        'id': 'sublimation.this-moment',
        'category': 'sublimation',
        'title': '这一刻',
        'pattern': '(?:这|那)一刻[，,]',
        'scope': 'all',
        'limit': 3,
        'webnovel': 3,
        'severity': 'low',
        'fix': '“这一刻”是在给镜头打追光。真重要的时刻，把发生了什么写清楚就够了。',
        'match': ['这一刻，他终于哭了。'],
        'nomatch': ['那天下午，他哭了。'],
        'source': 'renwei',
    },
    {
        'id': 'sublimation.ending-reflection',
        'category': 'sublimation',
        'title': '章末感悟',
        'pattern': '(?:知道|明白|相信|懂得)[^。！？\\n]{0,20}(?:一切|未来|明天|从此|再也不会|永远)|(?:未来|明天|前方)(?:的路)?(?:还很长|会更好|依然漫长)|(?:无论|不管)[^。！？\\n]{1,20}(?:都会|也会|都要)',
        'scope': 'narration',
        'limit': 3,
        'webnovel': 0,
        'severity': 'medium',
        'position': 'end',
        'fix': '章末不要替读者总结。停在一个动作、一句话或一个画面上，把感受留给读者。',
        'match': ['他知道，一切都会好起来的。', '未来的路还很长。'],
        'nomatch': ['他把灯关了。'],
        'source': 'renwei',
    },
    {
        'id': 'dialogue.adverb-tag',
        'category': 'dialogue',
        'title': '副词+说',
        'pattern': '(?:冷冷|淡淡|轻轻|缓缓|沉沉|低低|幽幽|默默|静静|柔柔|温柔|冷漠|平静|认真|严肃|疑惑|无奈|得意|愤怒|焦急)(?:的|地)?(?:说|说道|开口|回答|问道|笑道|道)(?=[：:，,。“"「]|$)',
        'scope': 'narration',
        'limit': 4,
        'webnovel': 3,
        'severity': 'medium',
        'fix': '让台词本身带出语气。实在需要，用一个动作代替副词：他把杯子放下。“随你。”',
        'match': ['她冷冷地说：', '他淡淡道：', '他缓缓开口：'],
        'nomatch': ['他说服了她。', '他说：'],
        'source': 'renwei',
    },
    {
        'id': 'dialogue.tag-density',
        'category': 'dialogue',
        'title': '说道/问道过密',
        'pattern': '说道|问道|答道|开口道|沉声道|冷声道|轻声道|低声道|厉声道|喝道|怒道|笑道|叹道',
        'scope': 'narration',
        'limit': 48,
        'webnovel': 8,
        'severity': 'low',
        'genres': {'gufeng': 12, 'rexue': 12},
        'fix': '标签太多显得啰嗦。对话轮流进行时读者分得清谁在说，可以省掉。',
        'match': ['他沉声道：'],
        'nomatch': ['他说：'],
        'source': 'renwei',
    },
    {
        'id': 'dialogue.essay-connector',
        'category': 'dialogue',
        'title': '台词里的书面连接词',
        'pattern': '然而|此外|因此|与此同时|总而言之|不仅如此|事实上|毫无疑问|显而易见|换句话说|综上所述',
        'scope': 'dialogue',
        'limit': 5,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '现实里没人这么说话。改成口语（“可是”“再说”“反正”），或者直接删掉。',
        'match': ['“然而，我们没有选择。”'],
        'nomatch': ['“可我们没得选。”'],
        'source': 'renwei',
    },
    {
        'id': 'dialogue.explain-feeling',
        'category': 'dialogue',
        'title': '台词解释情绪',
        'pattern': '我(?:真的|其实)?(?:很|非常|十分|特别)?(?:生气|难过|伤心|害怕|失望|开心|感动|愤怒|痛苦|内疚|嫉妒)[，,]\\s*因为',
        'scope': 'dialogue',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '人很少把自己的情绪和原因一口气说清楚。让他说半句、说反话，或者去吵一件不相干的小事。',
        'match': ['“我很生气，因为你骗了我。”'],
        'nomatch': ['“你又骗我。”'],
        'source': 'renwei',
    },
    {
        'id': 'dialogue.ai-filler',
        'category': 'dialogue',
        'title': 'AI 式台词',
        'pattern': '你知道吗[？?，,]|相信我[，,。！!]|听着[，,！!]|我向你保证|我答应你[，,。]',
        'scope': 'dialogue',
        'limit': 2,
        'webnovel': 2,
        'severity': 'low',
        'fix': '这些是翻译腔台词。换成这个人物自己的说法。',
        'match': ['“相信我，一切都会好的。”'],
        'nomatch': ['“信我一回。”'],
        'source': 'renwei',
    },
    {
        'id': 'modifier.reduplicated-adverb',
        'category': 'modifier',
        'title': '叠词+地',
        'pattern': '([\\u4e00-\\u9fff])\\1地(?=[\\u4e00-\\u9fff])',
        'scope': 'all',
        'limit': 12,
        'webnovel': 6,
        'severity': 'low',
        'genres': {'gufeng': 10},
        'fix': '“缓缓地”“静静地”连着用，句子就软了。挑一个最需要的留下，或者换个更准的动词。',
        'match': ['他缓缓地抬起头。', '她静静地看着窗外。'],
        'nomatch': ['他抬起头。'],
        'source': 'renwei',
    },
    {
        'id': 'modifier.intensifier',
        'category': 'modifier',
        'title': '程度副词',
        'pattern': '无比|极其|异常|格外|极为|分外|万分',
        'scope': 'all',
        'limit': 13,
        'webnovel': 6,
        'severity': 'low',
        'fix': '“无比”“极其”是在给形容词加音量。换一个更准的词，通常就不需要加强了。',
        'match': ['无比清晰', '极其安静'],
        'nomatch': ['很安静'],
        'source': 'renwei',
    },
    {
        'id': 'modifier.slightly',
        'category': 'modifier',
        'title': '微微',
        'pattern': '微微',
        'scope': 'all',
        'limit': 6,
        'webnovel': 4,
        'severity': 'low',
        'fix': '“微微”是 AI 的口头禅（微微一笑、微微点头、微微皱眉）。大部分删掉不影响意思。',
        'match': ['他微微点头。'],
        'nomatch': ['他点点头。'],
        'source': 'renwei',
    },
    {
        'id': 'modifier.faint',
        'category': 'modifier',
        'title': '淡淡的',
        'pattern': '淡淡(?:的|地)',
        'scope': 'all',
        'limit': 3,
        'webnovel': 3,
        'severity': 'low',
        'fix': '“淡淡的”什么都能修饰，所以什么也没修饰。写清楚是什么味、什么光。',
        'match': ['淡淡的香味'],
        'nomatch': ['一股桂花味'],
        'source': 'renwei',
    },
    {
        'id': 'modifier.adjective-stack',
        'category': 'modifier',
        'title': '形容词连串',
        'pattern': '(?:[\\u4e00-\\u9fff]{2,4}的[、，,]\\s*){2,}[\\u4e00-\\u9fff]{2,4}的',
        'scope': 'all',
        'limit': 1,
        'webnovel': 1,
        'severity': 'medium',
        'fix': '三个形容词抢一个名词，读者一个也记不住。留最意外的那个。',
        'match': ['冰冷的、坚硬的、粗糙的墙'],
        'nomatch': ['我的、你的、他的'],
        'source': 'renwei',
    },
    {
        'id': 'modifier.involuntary',
        'category': 'modifier',
        'title': '不禁/下意识',
        'pattern': '不禁|不由得|不由自主(?:地)?|情不自禁(?:地)?|下意识(?:地)?',
        'scope': 'all',
        'limit': 4,
        'webnovel': 4,
        'severity': 'low',
        'fix': '大部分“不禁”“下意识”删掉后，动作照样成立，还更干脆。',
        'match': ['他不禁笑了。', '下意识地后退'],
        'nomatch': ['他笑了。'],
        'source': 'renwei',
    },
    {
        'id': 'connector.essay',
        'category': 'connector',
        'title': '论文腔连接词',
        'pattern': '值得一提的是|总而言之|综上所述|换句话说|更重要的是|不可否认|毋庸置疑|显而易见的是|由此可见|众所周知',
        'scope': 'narration',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '这是写论文的词，放进小说一眼假。删掉，句子通常更好。',
        'match': ['值得一提的是，他从没输过。'],
        'nomatch': ['他从没输过。'],
        'source': 'renwei',
    },
    {
        'id': 'connector.common',
        'category': 'connector',
        'title': '常见连接词',
        'pattern': '然而|此外|与此同时|不仅如此|事实上|毫无疑问|因此',
        'scope': 'narration',
        'limit': 22,
        'webnovel': 3,
        'severity': 'low',
        'fix': '小说里的转折靠情节，不靠连接词。“然而”大多可以直接删。',
        'match': ['然而，他没有来。'],
        'nomatch': ['可他没来。'],
        'source': 'renwei',
    },
    {
        'id': 'residue.chat',
        'category': 'residue',
        'title': '聊天腔残留',
        'pattern': '以下是|希望(?:你|您)(?:会)?喜欢|(?:如果|若)(?:你|您)(?:需要|愿意|想要?)[^。\\n]{0,12}(?:我可以|可以继续|随时)|作为(?:一个)?(?:AI|人工智能|语言模型)|我(?:可以|能)(?:为你|帮你)(?:继续|修改|调整|续写)|字数统计[:：]',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'high',
        'fix': '这是模型跟你聊天的话，混进了正文。删掉。',
        'match': ['以下是第三章的正文：', '希望你喜欢这一章！'],
        'nomatch': ['他喜欢这一章。'],
        'source': 'renwei',
    },
    {
        'id': 'residue.markdown',
        'category': 'residue',
        'title': 'Markdown 残留',
        'pattern': '\\*\\*[^*\\n]{1,40}\\*\\*|^\\s*[-*+]\\s+\\S|^\\s*\\d+[.、]\\s+\\S',
        'scope': 'all',
        'limit': 0,
        'webnovel': 0,
        'severity': 'medium',
        'fix': '正文里出现了加粗或列表符号，这是聊天回复的格式。改回普通段落。',
        'match': ['他**终于**明白了。', '- 第一点'],
        'nomatch': ['他终于明白了。'],
        'source': 'renwei',
    },
    {
        'id': 'residue.halfwidth',
        'category': 'residue',
        'title': '半角标点',
        'pattern': '[\\u4e00-\\u9fff][,;:?!](?=[\\u4e00-\\u9fff“”])',
        'scope': 'all',
        'limit': 2,
        'webnovel': 2,
        'severity': 'low',
        'fix': '中文正文里混了半角标点，统一换成全角。',
        'match': ['他说,我们走吧'],
        'nomatch': ['他说，我们走吧'],
        'source': 'renwei',
    },
    {
        'id': 'zh.punct.repeat',
        'category': 'punctuation',
        'title': '重复标点',
        'pattern': '。。|，，|、、|；；|：：|！！|？？',
        'scope': 'all',
        'limit': 0,
        'severity': 'medium',
        'fix': '连用标点会让句子显得急躁。删掉多余的，或者用句号断开。',
        'match': ['他说。。', '她愣了，，没有说话。'],
        'nomatch': ['他停住了……', '她看着窗外——很久。'],
        'source': 'book-writer',
    },
    {
        'id': 'zh.punct.ellipsis',
        'category': 'punctuation',
        'title': '省略号过密',
        'pattern': '…{2,}|\\.{3,}',
        'scope': 'all',
        'limit': 67,
        'severity': 'low',
        'fix': '省略号成串出现会削弱节奏。留一两处真正犹豫的地方，其余用句号。',
        'match': ['他停住了……'],
        'nomatch': ['他说：“好。”'],
        'source': 'book-writer',
    },
    {
        'id': 'zh.punct.exclamation',
        'category': 'punctuation',
        'title': '感叹号过密',
        'pattern': '[!！]',
        'scope': 'all',
        'limit': 75,
        'severity': 'low',
        'fix': '感叹号靠密度取信。把强度放回动作和用词里。',
        'match': ['“快跑！”她喊道。'],
        'nomatch': ['“好。”他说。'],
        'source': 'book-writer',
    },
    {
        'id': 'zh.nonfiction.jargon',
        'category': 'jargon',
        'title': '行业黑话',
        'pattern': '赋能|抓手|闭环|底层逻辑|颗粒度|认知跃迁|降本增效|护城河|组合拳|生态位|范式转移|心智模型|链路',
        'scope': 'narration',
        'limit': 2,
        'severity': 'medium',
        'fix': '换成具体的人、事、数字。黑话会让读者觉得你在糊弄。',
        'match': ['这次改革为基层带来了新的抓手。'],
        'nomatch': ['他把钥匙放回抽屉，锁好。'],
        'source': 'human-writing',
    },
    {
        'id': 'zh.nonfiction.road-sign',
        'category': 'connector',
        'title': '论文路标词',
        'pattern': '值得注意的是|需要指出的是|从某种意义上(?:说|来说|讲)|只说对了一半|还有一层',
        'scope': 'narration',
        'limit': 1,
        'severity': 'medium',
        'fix': '删掉路标，直接说那件事。读者不需要被告知“注意”。',
        'match': ['值得注意的是，这个数字还在上升。'],
        'nomatch': ['这个数字还在上升。'],
        'source': 'human-writing',
    },
    {
        'id': 'zh.nonfiction.pivot',
        'category': 'structure',
        'title': '表面…其实…',
        'pattern': '表面(?:上)?[^。！？\\n]{0,40}(?:其实|实际|实则)|看似[^。！？\\n]{0,40}(?:其实|实际|实则)',
        'scope': 'narration',
        'limit': 2,
        'severity': 'medium',
        'fix': '先给事实，再给反转；或者删掉“其实”。',
        'match': ['表面上看，这只是一次普通调整，其实背后另有考虑。'],
        'nomatch': ['他表面上点了点头。'],
        'source': 'human-writing',
    },
    {
        'id': 'zh.nonfiction.nominalization',
        'category': 'modifier',
        'title': '名词化腔',
        'pattern': '进行(?:了|一次|一场|着)?[^。，！？\\n]{0,10}(?:调整|优化|升级|分析|讨论|沟通|梳理|复盘|迭代|探索|尝试|思考|规划|布局)|起到了?[^。，！？\\n]{0,12}的?作用|具有[^。，！？\\n]{0,10}(?:意义|价值)',
        'scope': 'narration',
        'limit': 2,
        'severity': 'medium',
        'fix': '把“进行了一次梳理”写成“梳理了一遍”，把动词还给动词。',
        'match': ['团队对流程进行了一次彻底的梳理。', '这次修改起到了关键作用。'],
        'nomatch': ['她把桌子擦了一遍。'],
        'source': 'human-writing',
    },
    {
        'id': 'zh.structure.heavy-de',
        'category': 'modifier',
        'title': '的的不休',
        'pattern': '(?:[^，。！？\\n]{2,12}的){4,}',
        'scope': 'narration',
        'limit': 4,
        'severity': 'low',
        'fix': '一句里“的”太多，读起来拖沓。砍掉修饰，或者拆成两句。',
        'match': ['那是一个穿着破旧的棉袄的瘦高的男人的背影。'],
        'nomatch': ['他走过去，把门关上。'],
        'source': 'human-writing',
    },
    {
        'id': 'zh.tech.vague-benefit',
        'category': 'jargon',
        'title': '空泛效果断言',
        'pattern': '(?:大大|显著|有效|全面|极大|充分|明显)(?:提高|提升|增强|改善|保障|降低|优化|简化|促进)(?:了)?[^，。！？\\n]{0,10}(?:效率|性能|安全性|可靠性|可用性|稳定性|管理水平|服务质量|运维效率|资源利用率|效果)',
        'scope': 'all',
        'limit': 2,
        'severity': 'medium',
        'fix': '写出具体指标、条件或对比结果，避免只给“显著提升”的结论。',
        'match': ['该方案显著提升了运维效率。'],
        'nomatch': ['该方案把平均故障恢复时间从 42 分钟降到 18 分钟。'],
        'source': 'book-writer',
    },
    {
        'id': 'zh.tech.vague-value',
        'category': 'jargon',
        'title': '空泛价值判断',
        'pattern': '(?:具有|有着)(?:重要|重大|深远|积极)(?:的)?(?:意义|价值|作用)|发挥了?[^，。！？\\n]{0,8}(?:重要|积极|关键|重大)作用|为[^，。！？\\n]{1,16}(?:提供|奠定)了[^，。！？\\n]{0,8}(?:有力|坚实|重要)(?:支撑|基础|保障)',
        'scope': 'all',
        'limit': 2,
        'severity': 'medium',
        'fix': '说明具体解决了什么问题、依据什么标准或带来了什么可测量变化。',
        'match': ['该平台建设具有重要的意义。', '为后续改造奠定了坚实基础。'],
        'nomatch': ['改造后，核心交换机 CPU 峰值从 80% 降到 35%。'],
        'source': 'book-writer',
    },
]

CATEGORY_NAMES.update({"punctuation": "标点", "jargon": "行业黑话", "rhythm": "节奏"})


def _compile(rule):
    compiled = dict(rule)
    compiled["_regex"] = re.compile(rule["pattern"], re.MULTILINE)
    compiled["_ban"] = list(rule.get("ban") or [])
    return compiled


COMPILED = [_compile(rule) for rule in RULES]
BY_ID = {rule["id"]: rule for rule in COMPILED}

# The technical profile keeps copy-editing, connector, jargon and non-fiction rules.
# Fiction clichés, dialogue, telling, sublimation, ornament and rhythm heuristics are left out.
TECHNICAL_RULE_IDS = {
    'connector.essay', 'connector.common',
    'residue.chat', 'residue.halfwidth',
    'zh.nonfiction.jargon', 'zh.nonfiction.road-sign',
    'zh.nonfiction.pivot', 'zh.nonfiction.nominalization',
    'zh.structure.heavy-de', 'structure.as-time-passes',
    'zh.punct.repeat', 'zh.punct.ellipsis', 'zh.punct.exclamation',
    'zh.tech.vague-benefit', 'zh.tech.vague-value',
}
TECHNICAL_COMPILED = [rule for rule in COMPILED if rule["id"] in TECHNICAL_RULE_IDS]


def _spans(rule, text):
    spans = []
    for match in rule["_regex"].finditer(text):
        if match.end() > match.start():
            spans.append((match.start(), match.end()))
    for literal in rule["_ban"]:
        start = 0
        while True:
            index = text.find(literal, start)
            if index < 0:
                break
            spans.append((index, index + len(literal)))
            start = index + len(literal)
    merged = []
    for begin, end in sorted(spans):
        if merged and begin < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((begin, end))
    return merged


def _scoped_text(paragraph, scope):
    if scope == "narration":
        return paragraph.narration
    if scope == "dialogue":
        return paragraph.dialogue
    return paragraph.text


def _snippet(text, begin, end, width=30):
    left = max(0, begin - width)
    right = min(len(text), end + width)
    body = re.sub(r"\s+", " ", text[left:right]).strip()
    return ("…" if left else "") + body + ("…" if right < len(text) else "")


def collect(rule, paragraphs):
    pool = paragraphs[-3:] if rule.get("position") == "end" else paragraphs
    hits = []
    for paragraph in pool:
        text = _scoped_text(paragraph, rule.get("scope", "all"))
        for begin, end in _spans(rule, text):
            hits.append({"line": paragraph.line_at(begin), "quote": _snippet(paragraph.text, begin, end)})
    return hits


def _han(paragraphs):
    return sum(textstats.han_count(paragraph.text) for paragraph in paragraphs)


def limit_for(rule, genre, baseline):
    genres = rule.get("genres") or {}
    if genre in ("gufeng", "rexue"):
        limit = genres.get(genre, rule.get("webnovel", rule.get("limit", 0)))
    elif genre == "webnovel":
        limit = rule.get("webnovel", rule.get("limit", 0))
    else:
        limit = rule.get("limit", 0)
    if baseline and rule["id"] in (baseline.get("rates") or {}):
        author = baseline["rates"][rule["id"]] * 1.25
        return round(max(author, limit * 0.5), 2)
    return limit


def rates(paragraphs, genre="default"):
    han = _han(paragraphs) or 1
    rules = TECHNICAL_COMPILED if genre == "technical" else COMPILED
    return {rule["id"]: round(len(collect(rule, paragraphs)) * 10000 / han, 2) for rule in rules}


def _finding(rule_id, level, title, category, count, detail, fix, hits):
    return {"rule": rule_id, "level": level, "title": title, "category": category,
            "count": count, "detail": detail, "fix": fix, "hits": hits}


def _leading(paragraph):
    items = textstats.sentences(paragraph.text)
    if not items:
        return None
    chars = textstats.HAN.findall(items[0])
    return "".join(chars[:2]) if len(chars) >= 2 else None


def rhythm_findings(paragraphs, baseline=None):
    findings = []
    lengths = [textstats.units(sentence) for paragraph in paragraphs for sentence in textstats.sentences(paragraph.text)]
    floor = 0.4
    if baseline and baseline.get("sentence_variation"):
        floor = round(min(baseline["sentence_variation"] * 0.75, 0.45), 2)
    if len(lengths) >= 20 and statistics.mean(lengths):
        variation = round(statistics.pstdev(lengths) / statistics.mean(lengths), 2)
        if variation < floor:
            findings.append(_finding("rhythm.sentence-cv", "REVIEW", "句长过于均匀", "rhythm", 1,
                                     f"句长变异系数 {variation}（目标 {floor}+）",
                                     "句子长短差不多，读起来像节拍器。紧张处用短句，铺陈处放长句，让长短交替出现。", []))
    narration = [paragraph for paragraph in paragraphs if paragraph.narration.strip()]
    if len(narration) >= 15:
        single = sum(1 for paragraph in narration if len(textstats.sentences(paragraph.narration)) == 1)
        ratio = single / len(narration)
        if ratio > 0.7:
            findings.append(_finding("rhythm.single-sentence", "REVIEW", "单句段过多", "rhythm", single,
                                     f"单句段占叙述段 {ratio:.0%}（上限 70%）",
                                     "大部分叙述段只有一句话，读起来像提纲。把相关的动作和细节合成完整的段落。", []))
    runs, previous, start, length = [], None, None, 0
    for paragraph in narration:
        opening = _leading(paragraph)
        if opening and opening == previous:
            length += 1
        else:
            if previous and length > 3:
                runs.append({"line": start.line, "quote": f"连续 {length} 段以「{previous}」开头"})
            previous, start, length = opening, paragraph, 1
    if previous and length > 3:
        runs.append({"line": start.line, "quote": f"连续 {length} 段以「{previous}」开头"})
    if runs:
        findings.append(_finding("rhythm.same-opening", "REVIEW", "连续段落同一开头", "rhythm", len(runs),
                                 f"{len(runs)} 处连续 4 段以上同开头",
                                 "连续几段都用同样两三个字开头。换一个切入点：从动作、物件、声音或对话开始。", runs))
    return findings


def audit(paragraphs, baseline=None, ignores=(), genre="default"):
    han = _han(paragraphs) or 1
    ignores = set(ignores)
    findings = []
    rules = TECHNICAL_COMPILED if genre == "technical" else COMPILED
    for rule in rules:
        if rule["id"] in ignores:
            continue
        hits = collect(rule, paragraphs)
        if not hits:
            continue
        limit = limit_for(rule, genre, baseline)
        current = len(hits) * 10000 / han
        if limit == 0:
            exceeded, detail = True, f"出现 {len(hits)} 次"
        else:
            exceeded = current > limit
            detail = f"{current:.1f} 次 / 万汉字（限额 {limit:g}）"
        if not exceeded:
            continue
        level = "FIX" if rule["severity"] == "high" else "REVIEW"
        findings.append(_finding(rule["id"], level, rule["title"], rule["category"], len(hits), detail, rule["fix"], hits))
    if genre != "technical":
        for finding in rhythm_findings(paragraphs, baseline):
            if finding["rule"] not in ignores:
                findings.append(finding)
    return findings


def _example_text(example, scope):
    if scope == "all":
        return example
    narration, dialogue = textstats.split_dialogue(example)
    return narration if scope == "narration" else dialogue


def validate_examples(rules=RULES):
    """Returns a list of problems: a match example that does not hit, or a nomatch example that does."""
    problems = []
    for rule in rules:
        compiled = _compile(rule)
        scope = rule.get("scope", "all")
        for example in rule.get("match", []):
            if not _spans(compiled, _example_text(example, scope)):
                problems.append(f"{rule['id']}: match example does not hit: {example}")
        for example in rule.get("nomatch", []):
            if _spans(compiled, _example_text(example, scope)):
                problems.append(f"{rule['id']}: nomatch example hits: {example}")
    return problems
