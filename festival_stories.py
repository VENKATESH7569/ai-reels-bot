"""Hyderabad Telugu calendar. Use exact IST civil dates, never repeat lunar dates annually.
https://www.drikpanchang.com/telugu/calendar/telugu-calendar.html?geoname-id=1269843&year=2027
"""

CALENDAR = {
    "2027-03-06": (
        "Maha Shivaratri",
        "sb4.7",
        "Shiva forgives Daksha",
        "Shiva",
        "Bhagavata Purana 4.7",
        "A sacrifice lies in ruins. Shiva offers forgiveness and gives instructions to restore Daksha. Daksha revives and sees Shiva. Hostility gives way to tears and prayer. Focus on mercy, without graphic imagery.",
    ),
    "2027-04-15": (
        "Sri Rama Navami",
        "v1.18",
        "Rama is born in Ayodhya",
        "Rama",
        "Valmiki Ramayana, Bala Kanda 18",
        "After Dasharatha has longed for a child, Kausalya gives birth to Rama. His brothers are born too. Celebrations fill Ayodhya. Vasishtha names the children. Show the contrast between longing and joy.",
    ),
    "2027-05-31": (
        "Hanuman Jayanthi",
        "v6.74",
        "Hanuman carries the mountain of healing herbs",
        "Hanuman",
        "Valmiki Ramayana, Yuddha Kanda 74",
        "Jambavan asks for Hanuman among the fallen warriors. Hanuman races to the mountain for four herbs. The herbs hide, so he carries the summit back. Its fragrance restores the warriors. He returns the peak.",
    ),
    "2027-08-25": (
        "Krishna Janmashtami",
        "sb10.3",
        "Vasudeva carries newborn Krishna through the Yamuna",
        "Krishna",
        "Bhagavata Purana 10.3",
        "Krishna appears to Devaki and Vasudeva in prison and assumes infant form. The guards sleep, doors open, Shesha shelters the baby and the river allows passage. Vasudeva exchanges the infants and returns.",
    ),
    "2027-10-09": (
        "Vijayadashami (Dasara)",
        "v6.108",
        "Rama defeats Ravana in Lanka",
        "Rama",
        "Valmiki Ramayana, Yuddha Kanda 108",
        "The battle remains unresolved. Matali reminds Rama of Brahma’s weapon. Rama draws the bow, the arrow defeats Ravana and returns to the quiver. The vanaras rejoice. Keep it non-graphic.",
    ),
    "2027-10-29": (
        "Deepavali",
        "v6.128",
        "Bharata returns the kingdom to Rama",
        "Rama",
        "Valmiki Ramayana, Yuddha Kanda 128",
        "Bharata asks Rama to take his kingdom back. Rama accepts. The brothers enter Ayodhya and Vasishtha conducts the coronation. Show reunion after exile. Do not add lamp rituals to the source.",
    ),
}

RESERVED = {row[1] for row in CALENDAR.values()}


def special(day, history):
    from episode_library import key

    if day not in CALENDAR:
        return None
    festival, ref, title, deity, source, outline = CALENDAR[day]
    if any(
        r.get("episode_id") == ref
        or key(r.get("topic")) == key(title)
        or key(r.get("source")) == key(source)
        for r in history
    ):
        return None
    return dict(
        title=title,
        deity=deity,
        episode_id=ref,
        source=source,
        appearances=0,
        occasion=festival,
        beats=outline
        + " Connect the story to "
        + festival
        + " in the Telugu description. Start the voice with the action. Never present the festival date as the historic date of the event.",
    )
