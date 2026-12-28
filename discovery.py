"""Episode-specific Telugu publishing copy shared by previews and both uploaders."""

import re
import unicodedata
from typing import NamedTuple


class Episode(NamedTuple):
    title: str
    hook: str
    summary: str
    tags: str  # deity, episode, alternate spelling, Telugu deity, Telugu episode


EPISODES = {
    "Krishna lifts Govardhana": Episode(
        "శ్రీకృష్ణుడు గోవర్ధన గిరిని ఎందుకు ఎత్తాడు?",
        "ఊరంతా వానలో చిక్కుకుంటే ఒక చిటికెన వేలు ఏం చేయగలదు?",
        "శ్రీకృష్ణుడు గోవర్ధన గిరిని ఎత్తి గోకులవాసులకు ఆశ్రయం ఇచ్చాడు.",
        "SriKrishna Govardhan GovardhanaGiri శ్రీకృష్ణుడు గోవర్ధనగిరి",
    ),
    "Shiva drinks the poison": Episode(
        "శివుడి గొంతు నీలంగా ఎందుకు మారింది?",
        "అమృతం కోసం సముద్రాన్ని మథిస్తే ముందుగా విషం వచ్చింది. దాన్ని ఎవరు ఆపగలరు?",
        "క్షీరసాగర మథనంలో వెలువడిన హాలాహలాన్ని స్వీకరించిన శివుడికి నీలకంఠుడనే పేరు వచ్చింది.",
        "LordShiva Neelakantha SamudraManthan శివుడు నీలకంఠుడు",
    ),
    "Vishnu frees Gajendra": Episode(
        "గజేంద్ర మోక్షం | గజేంద్రుడి మొర విన్న శ్రీమహావిష్ణువు",
        "మొసలి పట్టు నుంచి తప్పించుకోలేని గజేంద్రుడు తొండంతో ఏం ఎత్తాడు?",
        "గజేంద్రుడు తామరపువ్వుతో ప్రార్థించినప్పుడు శ్రీమహావిష్ణువు వచ్చి అతన్ని రక్షించాడు.",
        "LordVishnu GajendraMoksham GajendraMoksha శ్రీమహావిష్ణువు గజేంద్రమోక్షం",
    ),
    "Hanuman crosses the ocean": Episode(
        "హనుమంతుడు సముద్రాన్ని ఎలా దాటాడు?",
        "లంకకు చేరాలంటే ఎదురుగా అంతులేని సముద్రం. హనుమంతుడు ఎలా సిద్ధమయ్యాడు?",
        "సీతమ్మ జాడ కోసం హనుమంతుడు మహేంద్ర పర్వతం నుంచి లంక వైపు దూకాడు.",
        "Hanuman SundaraKanda Anjaneya హనుమంతుడు సుందరకాండ",
    ),
    "Varaha raises the earth": Episode(
        "వరాహావతారం | భూమిని వరాహస్వామి ఎలా పైకి తెచ్చాడు?",
        "నీటిలో మునిగిన భూమిని పైకి తేవడానికి విష్ణువు ఏ రూపం ధరించాడు?",
        "వరాహస్వామి తన దంతాలపై భూమిని మోసి జలాల నుంచి పైకి తెచ్చాడు.",
        "VarahaSwamy VarahaAvatar LordVishnu వరాహస్వామి వరాహావతారం",
    ),
    "Krishna subdues Kaliya": Episode(
        "కాళీయ మర్దనం | శ్రీకృష్ణుడు పడగలపై ఎందుకు నాట్యం చేశాడు?",
        "యమునలో విషం వ్యాపించింది. బాలకృష్ణుడు నదిలోకి ఎందుకు దూకాడు?",
        "శ్రీకృష్ణుడు కాళీయుడి పడగలపై నాట్యం చేసి యమునను విషం నుంచి కాపాడాడు.",
        "SriKrishna KaliyaMardan KalingaNarthana శ్రీకృష్ణుడు కాళీయమర్దనం",
    ),
    "Narasimha appears from the pillar": Episode(
        "స్తంభం నుంచి నరసింహస్వామి ఎలా ప్రత్యక్షమయ్యాడు?",
        "ఆ స్తంభంలో కూడా హరి ఉన్నాడా? ప్రహ్లాదుడి నమ్మకానికి పరీక్ష ఎదురైంది.",
        "ప్రహ్లాదుడి మాట నిలబెట్టడానికి నరసింహస్వామి స్తంభం నుంచి ప్రత్యక్షమయ్యాడు.",
        "NarasimhaSwamy Prahlada NarasimhaAvatar నరసింహస్వామి ప్రహ్లాదుడు",
    ),
    "Vamana asks for three steps": Episode(
        "వామనుడు బలి చక్రవర్తిని మూడు అడుగులే ఎందుకు అడిగాడు?",
        "రెండు అడుగులతో లోకాలన్నీ నిండిపోయాయి. మూడో అడుగు ఎక్కడ వేయాలి?",
        "వామనుడికి ఇచ్చిన మాట నిలబెట్టుకోవడానికి బలి చక్రవర్తి తన తలను సమర్పించాడు.",
        "Vamana BaliChakravarthi VamanaAvatar వామనుడు బలిచక్రవర్తి",
    ),
    "Hanuman meets Surasa": Episode(
        "హనుమంతుడు సురస నోటి నుంచి ఎలా బయటపడ్డాడు?",
        "సురస నోరు ఎంత పెద్దదైతే హనుమంతుడు అంత పెరిగాడు. మరి ఒక్కసారిగా ఎందుకు చిన్నవాడయ్యాడు?",
        "లంకకు వెళ్తున్న హనుమంతుడిని సురస అడ్డుకుంది. ఆమె షరతు నెరవేరింది, రామకార్యమూ ఆగలేదు.",
        "Hanuman Surasa SundaraKanda హనుమంతుడు సురస",
    ),
    "Krishna welcomes Sudama": Episode(
        "శ్రీకృష్ణుడు, కుచేలుడు | ఒక్క గుప్పెడు అటుకుల కథ",
        "శ్రీకృష్ణుడు రెండో గుప్పెడు అటుకులు తీసుకోబోతే రుక్మిణి ఎందుకు ఆపింది?",
        "కుచేలుడిగా మనకు తెలిసిన సుదాముడు తన మిత్రుడు శ్రీకృష్ణుడికి తెచ్చింది చిన్న అటుకుల మూట. ఇంటికి తిరిగొచ్చేసరికి అతని గుడిసె స్థానంలో ఏం కనిపించింది?",
        "SriKrishna Kucheludu Sudama శ్రీకృష్ణుడు కుచేలుడు",
    ),
    "Rama lifts the bow at Mithila": Episode(
        "శ్రీరాముడు శివధనుస్సును ఎలా విరిచాడు?",
        "ఐదు వేల మంది తెచ్చిన శివధనుస్సును శ్రీరాముడు ఒక్కడే ఎలా ఎత్తాడు?",
        "మిథిలలో శ్రీరాముడు శివధనుస్సును ఎక్కుపెట్టగానే అది విరిగింది. జనకుడికి సీతమ్మ వివాహం గురించి తాను చేసిన ప్రతిజ్ఞ గుర్తొచ్చింది.",
        "SriRama ShivaDhanush SitaSwayamvar శ్రీరాముడు శివధనుస్సు",
    ),
    "Matsya guides the boat": Episode(
        "మత్స్యావతారం | ప్రళయంలో నావకు దారి చూపిన విష్ణువు",
        "చిన్న చేపగా కనిపించిన విష్ణువు ప్రళయంలో నావకు ఎలా దారి చూపాడు?",
        "ప్రళయ జలాల్లో నావను మత్స్యమూర్తి కొమ్ముకు కట్టారు. ఆ నావలో ఎవరెవరు ఉన్నారు?",
        "MatsyaAvatar LordVishnu MatsyaAvatara విష్ణువు మత్స్యావతారం",
    ),
    "Hanuman gives Sita the ring": Episode(
        "హనుమంతుడు సీతమ్మకు రాముడి ఉంగరం ఎందుకు ఇచ్చాడు?",
        "అశోకవనంలో ఒక చిన్న ఉంగరం సీతమ్మకు ఎంత ధైర్యం ఇచ్చిందో తెలుసా?",
        "హనుమంతుడు రాముడి ఉంగరాన్ని సీతమ్మకు అందించాడు. ఆ గుర్తుతో తాను రామదూతనని ఆమెకు నమ్మకం కలిగించాడు.",
        "Hanuman SitaDevi SundaraKanda హనుమంతుడు సీతమ్మ",
    ),
    "Krishna shows Yashoda the universe": Episode(
        "బాలకృష్ణుడి నోట్లో యశోద ఏం చూసింది?",
        "మట్టి తిన్నాడేమోనని యశోద తన బిడ్డ నోరు తెరవమంది. అందులో ఆమెకు తానే ఎలా కనిపించింది?",
        "బాలకృష్ణుడి నోట్లో యశోదకు విశ్వమంతా కనిపించింది. ఆ అపూర్వ దర్శనం తర్వాత ఆమె తన బిడ్డను గుండెలకు హత్తుకుంది.",
        "SriKrishna Yashoda BalaKrishna బాలకృష్ణుడు యశోద",
    ),
    "Shiva receives the Ganga": Episode(
        "శివుడు గంగను జటల్లో ఎందుకు బంధించాడు?",
        "గంగ నేరుగా భూమిపై పడితే ఆ వేగాన్ని ఎవరు తట్టుకోగలరు?",
        "భగీరథుడి తపస్సుకు శివుడు మెచ్చి గంగను తన జటల్లో ధరించాడు. అక్కడి నుంచి గంగ భూమికి ఎలా చేరింది?",
        "LordShiva GangaAvataran Bhagiratha శివుడు గంగావతరణం",
    ),
    "Kurma supports Mount Mandara": Episode(
        "కూర్మావతారం | మందర పర్వతాన్ని విష్ణువు ఎందుకు మోశాడు?",
        "దేవతలూ అసురులూ మథిస్తుంటే మందర పర్వతం మునిగిపోతోంది. దానికి ఆధారం ఎవరు?",
        "క్షీరసాగర మథనంలో విష్ణువు కూర్మరూపం ధరించి మందర పర్వతాన్ని తన వీపుపై నిలిపాడు.",
        "KurmaAvatar SamudraManthan LordVishnu కూర్మావతారం క్షీరసాగరమథనం",
    ),
}


def clean(value):
    if not isinstance(value, str):
        return ""
    return " ".join(
        re.sub(r"[#＃]\S*", "", value).replace("<", "").replace(">", "").split()
    )


def episode(script, language):
    if language == "te" and not script.get("series_line"):
        return EPISODES.get(script.get("topic_title"))


def telugu(text):
    return bool(re.search("[అ-౿]", text))


def on_topic(text, entry):
    return telugu(text) and any(t[:4] in text for t in entry.tags.split()[3:])


def youtube_tags(script, language):
    entry = episode(script, language)
    if entry:
        return entry.tags.split() + [script["topic_title"], "Telugu devotional stories"]
    return keywords(script, language, "youtube")[:8]


def title_for(script, language):
    entry = episode(script, language)
    title = clean(script.get("display_title") or script.get("title"))
    if entry and (not on_topic(title, entry) or len(title) > 85):
        return entry.title
    if len(title) > 95:
        title = title[:95].rsplit(" ", 1)[0]
    return title or clean(script.get("topic_title"))[:95]


def keywords(script, language, platform):
    entry = episode(script, language)
    if entry:
        deity, story, alias, local, event = entry.tags.split()
        if platform == "instagram":
            return [deity, story, local, "TeluguStories", "AIgenerated"]
        return [
            deity,
            story,
            alias,
            local,
            event,
            "TeluguShorts",
            "TeluguStories",
            "భక్తికథలు",
            "MythologyShorts",
            "God",
            "AIgenerated",
        ]
    tags = []
    seen = {"shorts", "reels", "viral", "trending", "fyp", "aigenerated"}
    raw_tags = script.get("hashtags") or []
    if isinstance(raw_tags, str):
        raw_tags = raw_tags.split()
    from epic_rotation import INDEX
    epic=INDEX.get(script.get("episode_id"))
    if epic:
        tradition={"dw":"Mahabharata","tr":"Ramayana","pu":"Bhagavatam"}[epic[1]]
        raw_tags=[epic[2],tradition,"TeluguStories",*raw_tags]
    for raw in raw_tags:
        if not isinstance(raw, str):
            continue
        tag = unicodedata.normalize("NFC", raw.strip().lstrip("#"))
        if (
            0 < len(tag) <= 40
            and tag.casefold() not in seen
            and all(c == "_" or unicodedata.category(c)[0] in "LMN" for c in tag)
        ):
            tags.append(tag)
            seen.add(tag.casefold())
    return tags[: 4 if platform == "instagram" else 10] + ["AIgenerated"]
