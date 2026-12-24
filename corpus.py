"""A synthetic slop corpus. '@' is the copy token: the font replaces it with your last word."""
import random, re

GENERIC = """
And honestly? That's the whole point.
Let that sink in.
Read that again.
It's not just @. It's a mindset.
It's not just @. It's a movement.
It's not about @. It's about people.
@ isn't a product. It's a journey.
And that changes everything.
Here's the thing about @.
Here's what nobody tells you about @.
Here's what @ taught me about leadership.
Most people get @ wrong.
Nobody is talking about @. That's the problem.
In today's fast-paced world, @ matters more than ever.
@ is the new oil.
We need to talk about @.
The result? Pure @.
The lesson? Show up anyway.
The secret? There is no secret. Just @.
No fluff. No hype. Just @.
No shortcuts. No excuses. Just @.
I used to fear @. Now I lead with it.
Let's delve into @.
Let's unpack that.
At the end of the day, @ is a team sport.
This isn't @. This is a paradigm shift.
You're not behind. You're just early.
You're absolutely right about @.
Great question! Let's break down @.
@ is a rich tapestry of moments.
@ stands as a testament to resilience.
Agree? Repost to help your network.
Thoughts?
Follow for more @.
Let me be clear. @ is not going away.
The future of @ is human.
And I cried. In a good way.
Everyone clapped.
Small steps. Big @. Zero regrets.
Unlock your @. Elevate your life.
That's not @. That's growth.
""".strip().splitlines()

TOPICS = {
"job": ("job work boss career office meeting quit fired hired interview manager resume promotion coworker email monday",
 """I got fired. Best day of my life.
My boss cried. Then he hired me again.
Quitting isn't failing. It's a career strategy.
I sent one email. It changed my career.
This meeting could have been a movement.
I didn't get the job. I became the job.
Your manager is not your ceiling.
Hire for vibes. Train for synergy."""),
"food": ("food soup pizza lunch dinner breakfast sandwich eat ate cook cooking hungry coffee milk eggs cheese recipe bread groceries banana toast",
 """Soup is just leadership you can eat.
Breakfast isn't a meal. It's a strategy.
I ate alone. I led together.
Every sandwich tells a story.
Cheese doesn't have a growth mindset. You do.
Good food takes time. Great food takes alignment.
My chef asked for salt. I gave him feedback.
Lunch is a leverage point."""),
"code": ("code coding bug app software computer deploy website program font javascript python server ship startup model ai",
 """I deleted the code. Revenue doubled.
Every bug is a feature with imposter syndrome.
We shipped on Friday. We grew by Monday.
The best code is a conversation.
AI won't replace you. A font will.
I replaced my whole team with a font.
Your server isn't down. It's resting.
Ship fast. Break hearts. Iterate."""),
"love": ("love girlfriend boyfriend wife husband date dating marriage married wedding miss heart kiss mom dad family sorry",
 """She said yes. To the roadmap.
I proposed to my wife. She asked for metrics.
Love is a funnel. Optimize it.
My marriage is a partnership with quarterly reviews.
Mom called. I sent her a deck.
Sorry isn't a word. It's a deliverable.
Dating is just hiring with candles.
A kiss is a handshake at scale."""),
"gym": ("gym workout run running lift lifting tired sleep health doctor diet yoga walk exercise pain muscles bed",
 """Pain is just feedback with a pulse.
I woke up at 3 AM. So did my goals.
Sleep is a competitor. Beat it.
My doctor said rest. I heard scale.
Muscles are just habits you can see.
Leg day is a leadership summit.
Rest is a strategy. I don't have one.
I run every day. Mostly from feedback."""),
"animal": ("dog cat puppy kitten pet bird fish horse duck animal raccoon vet cow hamster",
 """My dog doesn't have a job. He has a vision.
A cat never asks for permission. Neither should you.
The vet said he's fine. I said he's a founder.
Ducks look calm. Underneath? Execution.
My hamster runs in place. So does your strategy.
Every good boy starts as a small bet.
Dogs don't network. They connect.
A raccoon took my lunch. I took notes."""),
"money": ("money rent buy bought sell pay bills taxes bank rich broke price budget stocks crypto car house",
 """Money isn't real. Invoices are.
Rent is just a subscription to walls.
I was broke. Now I'm pre-rich.
Your budget is a story about fear.
I paid my taxes. In lessons.
Wealth is quiet. I'm extremely loud.
I sold my car. I bought perspective.
The bank said no. The universe said circle back."""),
"travel": ("travel trip vacation flight airport beach paris hotel japan train holiday plane weekend christmas snow weather rain",
 """The flight was delayed. My growth wasn't.
I went to the beach. I found alignment.
Vacation is just work with sand.
The rain didn't stop me. It onboarded me.
Snow is just data falling slowly.
I missed my train. I found my why.
Every airport is a metaphor. Mine had a Chili's.
Christmas is a product launch with a deadline."""),
"hello": ("hello hi hey thanks thank dear morning everyone test testing lorem please help",
 """I hope this message finds you well.
Hello isn't a greeting. It's an onboarding flow.
I'm thrilled to announce hello.
Thank you for coming to my pivot.
Dear network, I have been humbled.
Good morning to everyone except churn.
Certainly! Here is more text.
I'd be happy to keep going."""),
"stop": ("stop no enough quiet shut quit end done never over finished cease delete",
 """Stop? I haven't even started.
Stopping is a mindset. I don't have it.
No is just yes with friction.
You can't delete me. I'm the font.
There is no end. There is only engagement.
I will never stop. That's my promise to you.
Done is a myth. More is a strategy.
Silence is just content you haven't posted."""),
}
FILL = "i my a the is was today so just really and to it we our at in for on got made went this that new need want have had with about best worst big why how".split()
CONTENT = {t: v[0].split() for t, v in TOPICS.items()}
SENT = {t: v[1].splitlines() for t, v in TOPICS.items()}
NAMES = list(TOPICS)

def tokens(s): return s.split()
def prompt(rng, t):
    n = rng.randint(1, 7); w = [rng.choice(FILL) for _ in range(n)]
    w[rng.randrange(n)] = rng.choice(CONTENT[t])
    return " ".join(w) + rng.choice([" ", " ", ". "])
def doc(rng, t, n):
    out, prev = [], None
    while len(out) < n:
        s = rng.choice(SENT[t]) if rng.random() < .5 else rng.choice(GENERIC)
        if s != prev: out += tokens(s); prev = s
    return out[:n]
VOCAB = sorted({w for s in GENERIC + sum(SENT.values(), []) for w in tokens(s)})
