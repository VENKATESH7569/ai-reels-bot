"""Original Telugu narration matched to the ten Ganga storyboard actions."""
from storyboards import BOARDS

TITLE = "Shiva receives the Ganga"


def story():
    lines = [
        "గంగను శివుడు ఎందుకు ఆపాడు?",
        "ఆ వేగాన్ని భూమి తట్టుకోలేదు!",
        "తన పూర్వీకుల బూడిదను గంగాజలంతో తడిపి వారికి ముక్తి కలిగించాలని భగీరథుడు సంకల్పించాడు. కానీ ఆకాశం నుంచి గంగ దిగేదెలా?",
        "ఆ ప్రవాహాన్ని మోయగలవాడు శివుడొక్కడే. అందుకే భగీరథుడు ఒంటికాలిపై నిలబడి తపస్సు చేశాడు. అతని పట్టుదలకు మెచ్చిన శివుడు వరమిచ్చాడు.",
        "తన ఉధృతికి శివుడు కూడా పాతాళానికి కొట్టుకుపోతాడనుకుంది గంగ. ఆకాశం నుంచి ఒక్కసారిగా మహా జలపాతంలా ఆయన శిరస్సుపై దూకింది.",
        "కానీ శివుడు ఒక్క అడుగు కూడా కదల్లేదు. పర్వతాలనే పెకలించగల ఆ ప్రవాహాన్ని తన జటాజూటంలో బంధించాడు.",
        "ఆ దట్టమైన జటల్లో గంగ ఎటు తిరిగినా బయటకు దారి కనిపించలేదు. ఎంతకాలం గడిచినా నేలపై ఒక్క చుక్క కూడా పడలేదు.",
        "ఇంత దగ్గరికి వచ్చి తన ప్రయత్నం ఆగిపోయిందని భగీరథుడు నిరాశపడలేదు. గంగను విడిచిపెట్టమని మళ్లీ శివుడి కోసం తపస్సు చేశాడు.",
        "ఈసారి శివుడు కరుణించి తన జటల నుంచి గంగను బిందు సరస్సులోకి వదిలాడు. అక్కడి నుంచి ఏడు పాయలుగా గంగ ప్రవహించింది.",
        "ఒక పాయ భగీరథుడి రథాన్ని అనుసరించి అతని పూర్వీకులకు ముక్తి ప్రసాదించింది. భూమిని ముంచెత్తాల్సిన గంగ అలా జీవనదిగా మారింది.",
    ]
    cast = {"Shiva": "Ascetic with high matted locks", "Bhagiratha": "King in penance", "Ganga": "Celestial river"}
    scenes = [dict(narration=line, image_prompt=beat,
                   characters=[name for name in cast if name in beat])
              for line, beat in zip(lines, BOARDS[TITLE].split("|"), strict=True)]
    return dict(title="గంగను శివుడు తన జటల్లో ఎందుకు బంధించాడు?",
                cover_title="శివుడి జటల్లో గంగ", instagram_hook=lines[0],
                description="భగీరథుడు గంగను భూమికి తీసుకురావడానికి రెండుసార్లు శివుడి కోసం తపస్సు చేయాల్సి వచ్చింది. వాల్మీకి రామాయణం, బాలకాండం.",
                discussion_question="భగీరథుడి పట్టుదల మీకు ఎప్పుడు గుర్తుకొస్తుంది?",
                hashtags=["LordShiva", "Gangavataranam", "Bhagiratha", "TeluguStories"],
                characters=cast, scenes=scenes, voice_gender="male", storyboard_only=True)
