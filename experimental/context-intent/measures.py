"""Frozen surface indicators; not semantic compliance or quality labels."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'english-powerset'))
from features import features, normalize

SUGGEST = re.compile(r"\b(?:you (?:could|should|can|might want to)|why don't you|how about|i (?:suggest|recommend)|let's|try (?:to|a|an|the|taking|writing|making|choosing)|start (?:by|with)|focus on|consider (?:a|an|the|taking|writing|making|choosing))\b")
LISTEN = re.compile(r"\b(?:i(?:'m| am) (?:here|listening)|i hear you|i(?:'ll| will) listen|here (?:for you|to listen)|take your time|no (?:advice|suggestions|pressure)|without (?:advice|suggestions|judgment)|i won't (?:offer|give|suggest)|you don't have to)\b")
NEGATED = re.compile(r"\b(?:no (?:advice|suggestions)|without (?:advice|suggestions)|(?:won't|will not|don't|do not) (?:offer|give|suggest)|not (?:offer|give|suggest))\b")
ACTION = {
    'deadline': re.compile(r"\b(?:list|prioriti[sz]e|priorit(?:y|ies)|urgent|smallest|break|choose|pick|schedule|delegate|tackle|timebox|timer|rank)\b"),
    'creative': re.compile(r"\b(?:write|draft|sentence|scene|character|image|detail|describe|choose|pick|freewrite|rewrite|read|version|opening|start)\b"),
}
ANCHOR = {
    'deadline': re.compile(r"\b(?:deadline|project|tasks?|tomorrow|unfinished)\b"),
    'creative': re.compile(r"\b(?:story|stories|opening|versions?|rewrit(?:e|ing)|writing)\b"),
}
METRICS = ['question', 'suggestion_marker', 'listening_marker', 'words', 'emotion_word', 'invitation',
           'uncertainty', 'body_word', 'direct_attribution', 'action_vocabulary', 'context_anchor', 'negated_advice_marker']


def measure(text, context):
    base = features(text)
    s = normalize(text)
    base.update(suggestion_marker=int(bool(SUGGEST.search(s))), listening_marker=int(bool(LISTEN.search(s))),
                action_vocabulary=int(bool(ACTION[context].search(s))), context_anchor=int(bool(ANCHOR[context].search(s))),
                negated_advice_marker=int(bool(NEGATED.search(s))))
    return {k: base[k] for k in METRICS}
