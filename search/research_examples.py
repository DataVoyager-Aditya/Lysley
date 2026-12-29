"""Verified sample articles for lessons that require an actual paper."""

import re


def needs_paper(*lines):
    text = " ".join(lines).lower()
    paper = re.search(r"\b(?:paper|abstract|research article)\b", text)
    task = re.search(r"\b(?:read|real|provided|given|sample|identify|extract|summarize|outline|figure|section|methods|claim|study)\w*\b", text)
    return bool(paper and task)


def example_paper(topic, task, focus):
    if re.search(r"\bworld models?\b", topic.lower()):
        intent = f"{task} {focus}".lower()
        if re.search(r"critique|critiquing|recent paper|dreamerv3|current world.model", intent):
            return {"title": "Mastering Diverse Domains through World Models", "publisher": "Hafner et al. · arXiv",
                    "section": "Abstract and Figure 2", "url": "https://arxiv.org/pdf/2301.04104#page=1",
                    "kind": "research", "language": "en",
                    "focus": "Identify the central claim in the abstract and use Figure 2 to check the range of domains evaluated."}
        if re.search(r"recurrent state.space|dreamer|latent dynamics|imagined rollout|imagination", intent):
            return {"title": "Dream to Control: Learning Behaviors by Latent Imagination", "publisher": "Hafner et al. · arXiv",
                    "section": "Latent dynamics and Algorithm 1", "url": "https://arxiv.org/pdf/1912.01603#page=2",
                    "kind": "research", "language": "en",
                    "focus": "Identify the model components on page 2 and follow one imagined trajectory through the pseudocode on page 3."}
        return {"title": "World Models", "publisher": "David Ha and Jürgen Schmidhuber",
                "section": "Putting Everything Together",
                "url": "https://worldmodels.github.io/#:~:text=Putting%20Everything%20Together",
                "kind": "research", "language": "en",
                "focus": "Trace how the encoder, memory and controller work together to select an action."}
    if not re.search(r"\b(?:semiconductors?|transistors?|mos2|mos₂)\b", topic.lower()):
        return None
    task = task.lower()
    if re.search(r"\b(?:abstract|paper structure|paper sections|research question)\b", task):
        section, page = "Abstract", 1
    elif re.search(r"\b(?:fabrication|methods|experimental setup|replicate)\b", task):
        section, page = "Methods", 8
    elif re.search(r"\b(?:figures?|plots?|graphs?|curves?|results)\b", task):
        section, page = "Results and Figure 4", 5
    elif re.search(r"\b(?:conclusion|discussion|critique|claims?|limitations)\b", task):
        section, page = "Discussion", 5
    else:
        section, page = "Abstract", 1
    return {"title": "The Integration of Sub-10 nm Gate Oxide on MoS₂ with Ultra Low Leakage and Enhanced Mobility",
            "publisher": "Scientific Reports", "section": section,
            "url": f"https://www.nature.com/articles/srep11921.pdf#page={page}",
            "kind": "research", "language": "en", "focus": focus}
