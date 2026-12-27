#!/usr/bin/env python3
"""English prose-audit rules for Book Tools. Standard library only.

Rules are data: id, title, pattern, scope, limit (allowed hits per 1,000 words)
and advice. The default list is the upstream narrative rule set, kept unchanged.
The technical list is the smaller set used for technical and professional books:
narrative-only patterns, body cues, dialogue tags and story-level heuristics are
left out, while em dashes, lists and signposting are judged by density rather
than banned outright.
"""

import re


class Rule:
    def __init__(self, id, title, pattern, scope, limit, fix):
        self.id, self.title, self.scope, self.limit, self.fix = id, title, scope, limit, fix
        self.regex = re.compile(pattern, re.IGNORECASE | re.MULTILINE)


BODY_CUES = (
    r"jaw (?:clenched|tightened|set)|fists? clenched|chest tightened|stomach (?:dropped|twisted|churned)"
    r"|heart (?:pounded|hammered|raced)|breath (?:hitched|caught)|throat tightened"
    r"|a chill (?:ran|crept)|hands trembled|eyes widened|expression darkened|furrowed brow"
    r"|squared (?:his|her|their) shoulders|smile (?:didn['’]t|did not) reach|something cold (?:settled|crawled|spread)"
    r"|a wave of \w+ washed|a pang of|a flicker of|the ghost of a smile|breath (?:he|she|they|I) (?:didn['’]t|hadn['’]t)"
)

# Counted per 1,000 words, then compared with the author's own rate when known.
RATE_RULES = [
    Rule("em_dash", "Em dashes in narration", r"—|(?<=\w)--(?=\w)|\s--\s|(?<=\w) – (?=\w)", "narration", 0,
         "Use a period, comma, or colon, or rewrite the sentence."),
    Rule("dialogue_dash", "Em dashes inside dialogue", r"—(?=\s*[^\W\d_]{2,})", "dialogue", 0,
         "Keep dashes for a speaker being cut off. Rewrite other uses."),
    Rule("not_x_but_y", "'Not X but Y' constructions",
         r"\bnot\b[^.!?\n]{1,45},\s*but\b|\bnot (?:just|only|merely|simply)\b"
         r"|\b(?:wasn['’]t|isn['’]t|weren['’]t)\b[^.!?\n]{1,40}[.;]\s+(?:it|he|she|they) (?:was|were|is)\b",
         "narration", 1.5, "State the true thing directly unless the reader really believed X."),
    Rule("tricolon", "Lists of three", r"\b[^\W\d_]+, [^\W\d_]+,? and [^\W\d_]+\b", "narration", 3,
         "Try two items, four items, or the single strongest one."),
    Rule("participle_tail", "Significance tails (', reflecting...')",
         r",\s(?:reflecting|highlighting|underscoring|mirroring|emphasizing|emphasising|echoing|signaling|signalling|symbolizing|symbolising)\b",
         "narration", 1, "End the sentence earlier and let the image work."),
    Rule("un_adjective", "'Unspoken, unreadable' adjectives",
         r"\bun(?:spoken|nameable|readable|deniable|bidden|mistakable|flinching|settling)\b", "narration", 1,
         "Name what the POV character actually saw."),
    Rule("kind_of", "'The kind of X that' framing", r"\bthe (?:kind|sort|type) of \w+ (?:that|who|which)\b", "narration", 1,
         "Name the specific thing."),
    Rule("body_cliche", "Stock body reactions", BODY_CUES, "narration", 2,
         "Use an action specific to this character, or just name the emotion plainly."),
    Rule("silence_cliche", "'Hung in the air' phrases",
         r"\b(?:hung|sat|lingered) (?:in the air|between them)\b|\bsilence (?:stretched|hung|settled)\b|\bthe air was thick\b|\blanded like\b",
         "narration", 0.5, "Go straight to the next thing anyone did or said."),
    Rule("beat_cliche", "'A beat' and 'something shifted' phrases",
         r"\ba beat passed\b|\bfor a beat\b|\bsomething (?:shifted|flickered)\b|\blet out a (?:breath|sigh)\b|\bfor what felt like\b|\bthe moment stretched\b",
         "narration", 0.5, "Show the specific change, or cut the pause."),
    Rule("gerund_realization", "'Watching him, she realized' openers",
         r"(?:^|[.!?]\s+)(?:Watching|Turning|Standing|Looking|Sitting|Staring|Listening|Holding|Walking)\b[^,.\n]{0,40},\s(?:he|she|they|I)\s(?:realized|realised|wondered|thought|understood|knew|felt)\b",
         "narration", 0.5, "Make the action its own sentence, or cut the thought."),
    Rule("ai_vocabulary", "Overused AI words",
         r"\b(?:delve[sd]?|delving|tapestry|testament|underscore[sd]?|pivotal|intricate|intricacies|meticulous(?:ly)?"
         r"|showcas(?:e|es|ed|ing)|fostering|leverag(?:e|es|ed|ing)|interplay|bolstered|garner(?:ed|s)?|navigat(?:e|ing) the complexities)\b",
         "narration", 0.5, "Use the plain word a person would say."),
    Rule("fancy_tag", "Fancy dialogue tags",
         r"[\"”]\s*,?\s*(?:he|she|they|I|[A-Z]\w+)\s(?:murmured|breathed|exhaled|rasped|mused|pondered|intoned|purred)\b",
         "all", 1.5, "Use 'said', an action beat, or no tag."),
    Rule("adverb_tag", "Adverbs on dialogue tags",
         r"[\"”]\s*,?\s*(?:he|she|they|I|[A-Z]\w+)\s(?:said|asked|replied|whispered|muttered)\s\w+ly\b", "all", 0.5,
         "Let the line or an action carry the tone."),
    Rule("therapy_speak", "Therapy-speak in dialogue",
         r"\bwhat I['’]m hearing\b|\bthat['’]s valid\b|\bhold space\b|\bI need you to hear\b|\bprocess(?:ing)? (?:this|that)\b|\bI appreciate you\b",
         "dialogue", 0.5, "Let people deflect, misread, or change the subject."),
    Rule("filter_words", "Filter words",
         r"\b(?:noticed|realized|realised|wondered|seemed|sensed|observed)\b", "narration", 8,
         "Show the thing directly instead of the character perceiving it."),
    Rule("intensifiers", "Empty intensifiers",
         r"\b(?:very|really|quite|actually|basically|literally|simply|totally|extremely|incredibly|truly|suddenly|somehow)\b",
         "narration", 8, "Cut the word or choose a stronger one."),
]

# Technical and professional books: narrative devices are left out; density governs the rest.
TECHNICAL_RATE_RULES = [
    Rule("em_dash", "Em dashes",
         r"—|(?<=\w)--(?=\w)|\s--\s|(?<=\w) – (?=\w)", "all", 3,
         "Use a colon, parentheses, or a rewritten sentence when the dash is doing connective work."),
    Rule("not_x_but_y", "'Not X but Y' constructions",
         r"\bnot\b[^.!?\n]{1,45},\s*but\b|\bnot (?:just|only|merely|simply)\b"
         r"|\b(?:wasn['’]t|isn['’]t|weren['’]t)\b[^.!?\n]{1,40}[.;]\s+(?:it|he|she|they) (?:was|were|is)\b",
         "all", 2.5, "State the true condition directly unless the contrast is the point."),
    Rule("participle_tail", "Significance tails (', reflecting...')",
         r",\s(?:reflecting|highlighting|underscoring|mirroring|emphasizing|emphasising|echoing|signaling|signalling|symbolizing|symbolising)\b",
         "all", 1.5, "End the sentence earlier; let the fact carry its own significance."),
    Rule("ai_vocabulary", "Overused AI words",
         r"\b(?:delve[sd]?|delving|tapestry|testament|underscore[sd]?|pivotal|intricate|intricacies|meticulous(?:ly)?"
         r"|showcas(?:e|es|ed|ing)|fostering|leverag(?:e|es|ed|ing)|interplay|bolstered|garner(?:ed|s)?|navigat(?:e|ing) the complexities)\b",
         "all", 1, "Use the plain word a person would say."),
    Rule("tech_buzzwords", "Technical buzzwords and stock modifiers",
         r"\b(?:robust|seamless(?:ly)?|comprehensive|holistic|cutting[- ]edge|state[- ]of[- ]the[- ]art|game[- ]changer"
         r"|paradigm shift|synerg(?:y|ies|istic)|best[- ]in[- ]class|world[- ]class|next[- ]generation"
         r"|revolutionar(?:y|ize)|unlock(?:s|ed|ing)?|empower(?:s|ed|ing)?|streamline(?:s|d|ing)?"
         r"|elevate(?:s|d|ing)?|harness(?:es|ed|ing)?|dive into|let['’]s explore|in today['’]s)\b",
         "all", 1.5, "Replace with the concrete property, measurement, or constraint."),
    Rule("tech_filler", "Empty technical signposting",
         r"\b(?:it is (?:important|worth|necessary) to (?:note|mention)|it should be noted that|needless to say"
         r"|as we all know|in conclusion|in summary|at the end of the day|when it comes to|it is obvious that"
         r"|obviously|clearly)\b",
         "all", 1.5, "Delete the signpost or state the point directly."),
    Rule("tech_vague_claim", "Vague benefit or scale claims",
         r"\b(?:significantly|dramatically|greatly|substantially|tremendously|vastly)\s+"
         r"(?:improv\w+|increas\w+|reduc\w+|enhanc\w+|boost\w+|strengthen\w+|accelerat\w+)"
         r"|\b(?:plays?|played) (?:a )?(?:key|crucial|vital|important) role\b"
         r"|\bof (?:great|significant|vital) (?:importance|significance)\b",
         "all", 2, "Give the measured change, the condition, or the mechanism instead."),
    Rule("intensifiers", "Empty intensifiers",
         r"\b(?:very|really|quite|actually|basically|literally|simply|totally|extremely|incredibly|truly|suddenly|somehow)\b",
         "all", 8, "Cut the word or choose a stronger one."),
]

# Worth reading every time they appear.
ALWAYS_RULES = [
    Rule("chatbot", "Chatbot text left in the book",
         r"\bgreat question\b|\bI hope this helps\b|\blet me know if\b|\bhere(?:'|’| i)s? the (?:revised|updated|next|rewritten)\b|\bas an AI\b|\bin this (?:scene|chapter),",
         "narration", 0, "Delete it."),
    Rule("scaffolding", "Planning notes left in the book",
         r"\[(?:beat|turn|end here|todo|insert[^\]]*)\]|\bTODO\b|\binciting incident\b|\bcharacter arc\b|\brising tension\b",
         "narration", 0, "Delete it, or turn it into story."),
    Rule("explained_subtext", "Narrator explains the subtext",
         r"\bwhat (?:she|he|they) meant was\b|\b(?:she|he) was really saying\b|\bthey were really saying\b|\bit was (?:her|his|their) way of\b|\ba gesture that meant\b|\bas close as (?:she|he|they) (?:came|would come) to\b",
         "narration", 0, "Cut the explanation and trust the action."),
    Rule("theme_statement", "Theme stated outright",
         r"\b(?:she|he|they|I) (?:understood|realized|realised|knew),? (?:finally,? |at last,? |now,? |then,? )?that\b[^.!?\n]{0,80}\b(?:grief|love|forgiveness|memory|truth|home|loss|hope)\b"
         r"|\b(?:grief|love|forgiveness|memory|truth|loss|hope) (?:was|is) (?:not|never|a kind of|something)\b",
         "narration", 0, "Replace the idea with a concrete moment."),
    Rule("label_on_cue", "Emotion named right after a body cue",
         r"\b(?:jaw|chest|stomach|throat|breath|heart)\b[^.\n]{0,60}\.\s+[^.\n]{0,40}\b(?:anger|angry|fear|afraid|grief|relief|shame|panic|dread|rage)\b",
         "narration", 0, "Keep one half: the action or the plain emotion."),
    Rule("as_you_know", "'As you know' exposition",
         r"\bas you (?:know|remember|recall|well know)\b|\bneed I remind you\b|\byou['’]ll recall\b", "dialogue", 0,
         "Give one character a real reason not to know, or move it to narration."),
]

TECHNICAL_ALWAYS_RULES = [
    Rule("chatbot", "Chatbot text left in the book",
         r"\bgreat question\b|\bI hope this helps\b|\blet me know if\b|\bhere(?:'|’| i)s? the (?:revised|updated|next|rewritten)\b|\bas an AI\b|\bin this (?:chapter|section),",
         "all", 0, "Delete it."),
    Rule("scaffolding", "Planning notes left in the book",
         r"\[(?:todo|tbd|tba|citation needed|insert[^\]]*|need research[^\]]*)\]|\bTODO\b|\bTBD\b|\bTBA\b",
         "all", 0, "Resolve it, or replace it with [NEED RESEARCH: question] and log it."),
]

WISDOM_CLOSER = re.compile(
    r"\b(?:for now|would have to be enough|would have to do|maybe that was (?:enough|the point)|and that was enough|it was a start|understood now|knew then)\b[^.!?]{0,12}[.!?\"”]*\s*$",
    re.IGNORECASE,
)
DEFAULT_NAMES = re.compile(r"\b(Elara|Elias|Kael|Kaelen|Seraphina|Lyra|Aris|Thorne|Voss|Blackwood|Eldora)\b")
STOPWORDS = set(
    "a an and are as at be but by for from had has have he her his i if in into is it its me my no not of on or our "
    "she so than that the their them then there they this to up was we were what when which who will with would you".split()
)
RATE_RULE_IDS = {rule.id for rule in RATE_RULES}


def rate_rules(profile="default"):
    return TECHNICAL_RATE_RULES if profile == "technical" else RATE_RULES


def always_rules(profile="default"):
    return TECHNICAL_ALWAYS_RULES if profile == "technical" else ALWAYS_RULES
