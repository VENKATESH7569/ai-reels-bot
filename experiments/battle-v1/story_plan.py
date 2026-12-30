"""Preview-only source queue. No trend data, posting or network access."""
from collections import namedtuple
Story = namedtuple("Story","group id title source angle")
stories=[
 Story("Mahabharata","mb.wheel","Abhimanyu and the chariot wheel","Drona Parva, Abhimanyu-vadha","What could he lift when every weapon broke?"),
 Story("Ramayana","rv.indrajit","Lakshmana versus Indrajit","Yuddha Kanda, duel at Nikumbhila","Why did Vibhishana insist they hurry?"),
 Story("Temple","temple.ellora16","How can a temple be carved from the top down?","Archaeological Survey of India, Ellora Cave 16","Trace the cut through the rock. Distinguish construction evidence from local legend."),
 Story("Mahabharata","mb.jara","Bhima versus Jarasandha","Sabha Parva, Jarasandha-vadha","Why did this fight last so long?"),
 Story("Ramayana","rv.kumbha","Rama faces Kumbhakarna","Yuddha Kanda, Kumbhakarna battle","How did the vanaras regroup after the giant charged?"),
 Story("Temple","temple.konark","Why was Konark built like a chariot?","UNESCO World Heritage Centre, Sun Temple, Konarak","Follow the carved wheels to explain the solar chariot. Label folklore explicitly.")
]
def choose(history):
    used={r.get("episode_id") for r in history}
    last=next((s.group for row in reversed(history) for s in stories if row.get("episode_id")==s.id),None)
    available=[s for s in stories if s.id not in used]
    return min(available,key=lambda s:s.group==last,default=None)
if __name__=="__main__":
    h=[]
    for story in stories:
        assert choose(h)==story
        h.append(dict(episode_id=story.id))
    assert choose(h) is None
    print("Six unique story briefs. Temple briefs require source review before scripting.")
