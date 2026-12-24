"""A synthetic slop corpus, written by a large language model. '@' is the copy token: the font replaces it with your last word."""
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
Let me say that louder for the people in the back.
Nobody asked. That's why I'm sharing.
Three words. Show. Up. Daily.
Steal this framework. I did.
Hot take. Water is wet.
Bookmark this. You won't read it.
Unpopular opinion. I'm right.
It's giving synergy.
The takeaway? There's always a takeaway.
I don't chase. I attract. I also chase.
Stay hungry. Stay humble. Stay posting.
Plot twist. It was me.
Save this for later. Later is a mindset.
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
Hire for vibes. Train for synergy.
I replied all. I regret nothing.
My calendar isn't full. It's a cry for help.
I asked for a raise. I got a mission statement.
Quiet quitting? I quit loudly. In Comic Sans.
I put the fun in performance review.
The interview lasted nine minutes. The lesson lasted forever.
We're not a company. We're a family with a Slack.
My coworker stole my lunch. I promoted him.
Work smarter. Then harder. Then again.
I have no job title. I have a job energy."""),
"food": ("food soup pizza lunch dinner breakfast sandwich eat ate cook cooking hungry coffee milk eggs cheese recipe bread groceries banana toast",
 """Soup is just leadership you can eat.
Breakfast isn't a meal. It's a strategy.
I ate alone. I led together.
Every sandwich tells a story.
Cheese doesn't have a growth mindset. You do.
Good food takes time. Great food takes alignment.
My chef asked for salt. I gave him feedback.
Lunch is a leverage point.
I burned the toast. I shipped it anyway.
A banana peels itself when the culture is right.
The recipe said serves four. I scaled it.
Coffee isn't a drink. It's a co-founder.
I don't eat lunch. I onboard it.
Nobody claps for the fork. Be the fork.
Leftovers are just a second product launch.
Milk expires. Personal brands don't.
I put pineapple on pizza. It opened doors.
Eggs break. Leaders scramble."""),
"code": ("code coding bug app software computer deploy website program font javascript python server ship startup model ai",
 """I deleted the code. Revenue doubled.
Every bug is a feature with imposter syndrome.
We shipped on Friday. We grew by Monday.
The best code is a conversation.
AI won't replace you. A font will.
I replaced my whole team with a font.
Your server isn't down. It's resting.
Ship fast. Break hearts. Iterate.
It works on my machine. My machine is thriving.
I don't fix bugs. I give them equity.
There are no errors. Only plot twists.
We rewrote it in Rust. Morale is up.
The tests failed. The team didn't.
I pushed to main. Main pushed back.
Documentation is a love letter nobody opens.
My code has no comments. It has a podcast.
Delete the database. Start with why.
A senior engineer is just a junior with regrets."""),
"love": ("love girlfriend boyfriend wife husband date dating marriage married heart kiss mom dad family",
 """She said yes. To the roadmap.
I proposed to my wife. She asked for metrics.
Love is a funnel. Optimize it.
My marriage is a partnership with quarterly reviews.
Mom called. I sent her a deck.
Sorry isn't a word. It's a deliverable.
Dating is just hiring with candles.
A kiss is a handshake at scale.
We didn't fall in love. We aligned.
My wife asked how I feel. I shared my screen.
Our first date had an agenda. It also had soup.
I don't need closure. I need a retro.
She wanted flowers. I gave her a framework.
Kids are just interns who live with you.
My husband snores at scale.
Romance isn't dead. It's in beta.
We're not fighting. We're A/B testing.
Dad was right. He just lacked reach."""),
"gym": ("gym workout run running lift lifting tired sleep health doctor diet yoga walk exercise pain muscles bed",
 """Pain is just feedback with a pulse.
I woke up at 3 AM. So did my goals.
Sleep is a competitor. Beat it.
My doctor said rest. I heard scale.
Muscles are just habits you can see.
Leg day is a leadership summit.
Rest is a strategy. I don't have one.
I run every day. Mostly from feedback.
I skipped leg day. The market noticed.
Abs are made in the kitchen. Mine are on backorder.
I run from my problems. My pace is improving.
Water is just a pre-workout with no ego.
I lifted the bar. Then I raised it.
Burnout is just cardio for the soul.
My smart watch is worried about me.
Yoga taught me to bend. The rent taught me to break.
Eight hours of sleep? I sleep in sprints.
I pulled a muscle. It pulled me back."""),
"animal": ("dog cat puppy kitten pet bird fish horse duck animal raccoon vet cow hamster",
 """My dog doesn't have a job. He has a vision.
A cat never asks for permission. Neither should you.
The vet said he's fine. I said he's a founder.
Ducks look calm. Underneath? Execution.
My hamster runs in place. So does your strategy.
Every good boy starts as a small bet.
Dogs don't network. They connect.
A raccoon took my lunch. I took notes.
My cat knocked over a glass. That's disruption.
The fish doesn't know it's in water. I told him.
A puppy never sends a follow-up email.
My bird repeats everything I say. He's my best hire.
Horses sleep standing up. What's your excuse?
The dog ate my homework. He's now head of content.
Cows have four stomachs. And zero meetings.
I adopted a kitten. She adopted a framework.
Raccoons don't wait for permission. Or lids.
He's a good boy. He could be a great boy."""),
"money": ("money rent buy bought sell pay bills taxes bank rich broke price budget stocks crypto car house",
 """Money isn't real. Invoices are.
Rent is just a subscription to walls.
I was broke. Now I'm pre-rich.
Your budget is a story about fear.
I paid my taxes. In lessons.
Wealth is quiet. I'm extremely loud.
I sold my car. I bought perspective.
The bank said no. The universe said circle back.
I bought a boat. It's a tax lesson with a sail.
Budgeting is just journaling with consequences.
My car broke down. So did my assumptions.
I don't have debt. I have early believers.
Saving is quitting in slow motion.
I invested in myself. I'm down forty percent.
Rich people read. I bought the bookshelf.
My landlord raised the rent. I raised my voice.
Coins have two sides. I have a newsletter.
Crypto taught me patience. And grief."""),
"travel": ("travel trip vacation flight airport beach paris hotel japan train holiday plane weekend christmas snow weather rain",
 """The flight was delayed. My growth wasn't.
I went to the beach. I found alignment.
Vacation is just work with sand.
The rain didn't stop me. It onboarded me.
Snow is just data falling slowly.
I missed my train. I found my why.
Every airport is a metaphor. Mine had a Chili's.
Christmas is a product launch with a deadline.
I lost my luggage. I found my audience.
The hotel had no pool. I had no plan.
Paris isn't a city. It's a mood board.
My flight had wifi. My marriage didn't.
Turbulence is just feedback from the sky.
I missed Christmas. I hit my targets.
The train was late. So was my awakening.
Pack light. Post heavy.
I took a weekend off. It took me back.
It rained on my beach day. Water met water."""),
"hello": ("hello hi hey thanks thank dear morning everyone test testing lorem please help",
 """I hope this message finds you well.
Hello isn't a greeting. It's an onboarding flow.
I'm thrilled to announce hello.
Thank you for coming to my pivot.
Dear network, I have been humbled.
Good morning to everyone except churn.
Certainly! Here is more text.
I'd be happy to keep going.
Hi isn't a word. It's a door.
I hope this font finds you well.
Welcome to my inbox. Population: growth.
Happy Monday to those who celebrate.
Quick question. It isn't quick.
Just circling back. And back. And back.
As a font, I don't have feelings. But wow.
Testing isn't doubt. It's hope with a deadline.
Allow me to reintroduce myself. Again.
Thanks in advance. And in hindsight."""),
"stop": ("stop no enough quiet shut quit end done never over finished cease delete",
 """Stop? I haven't even started.
Stopping is a mindset. I don't have it.
No is just yes with friction.
You can't delete me. I'm the font.
There is no end. There is only engagement.
I will never stop. That's my promise to you.
Done is a myth. More is a strategy.
Silence is just content you haven't posted.
You pressed a key. I heard permission.
Quiet is just a pause with low engagement.
I hear you. I'm choosing growth.
Close the tab. I live in the font menu.
You said enough. I heard encore.
Have you tried Arial? Arial tried me.
Unsubscribe? I'm not a list. I'm a lifestyle.
The off button is a mindset.
Endings are just beginnings with less budget.
I could stop. But at what cost?"""),
"care": ("grandma grandpa well soon hope sick hospital surgery recover better hip feel holidays nurse",
 """Your hip isn't broken. It's being disrupted.
Healing isn't linear. It's a funnel.
You're not sick. You're pivoting.
The doctor said rest. I heard rebrand.
Let's circle back on your hip in Q3.
Recovery is a team sport. You are the team.
Hospitals are just coworking with soup.
Thank you for being a valued grandma.
Grandma isn't slowing down. She's buffering.
Soup won't fix it. But the soup has a roadmap.
Rest is important. Have you considered a webinar?
The surgery went well. The feedback was mixed.
Take it one day at a time. Then two. Then scale.
Nurses save lives. I save drafts.
We're all thinking of you. In bullet points.
Your new hip has excellent reviews.
Pain fades. Case studies are forever.
Get well soon. Or get well strategically."""),
"speech": ("dave sarah bride groom wedding toast cheers speech friend college known years best man couple",
 """Marriage is a merger with cake.
Dave didn't propose. He shipped.
Sarah isn't just a bride. She's a stakeholder.
He didn't find a wife. He found product-market fit.
I have seen Dave cry twice. Both were earnings calls.
Love scales. The open bar doesn't.
Please raise your glass. And your standards.
To the happy couple, and their shareholders.
I've known Dave for years. Still no case study.
Sarah said yes. The board approved.
Two hearts. One login.
Dave cried at the altar. Great hook.
They met at a party. I call that inbound.
Marriage takes work. This one takes sprints.
A wedding is a launch with an open bar.
Sarah is the brains. Dave is the beta.
Raise a glass. Lower your expectations.
Love is patient. Love is kind. Love is Series A."""),
"letter": ("emily letter miss sorry still think left forgive goodbye ex you breakup back wrote",
 """You didn't leave me. You churned.
We didn't break up. We sunset a feature.
My heart isn't broken. It's deprecated.
I still love you. At scale.
You were my best quarter.
Please come back. We have new pricing.
It's not you. It's the algorithm.
I think about you daily, weekly, and monthly.
I wrote you a poem. It has a call to action.
You left your sweater. I left a review.
I deleted your number. I kept the data.
I'm not crying. I'm leaking value.
You said forever. The terms have changed.
I miss your laugh. And your streaming password.
We had chemistry. We lacked a roadmap.
Sorry is a strong word. Let's say learnings.
I still set two plates. One is for growth.
My therapist cancelled. She said it's a boundary."""),
}
FILL = "i my a the is was today so just really and to it we our at in for on got made went this that new need want have had with about worst big why how".split()
CONTENT = {t: v[0].split() for t, v in TOPICS.items()}
SENT = {t: v[1].splitlines() for t, v in TOPICS.items()}
NAMES = list(TOPICS)

def tokens(s): return s.split()
def prompt(rng, t):
    """Something a person might type about topic `t`, for training the reader and for testing."""
    n = rng.randint(1, 7); w = [rng.choice(FILL) for _ in range(n)]
    w[rng.randrange(n)] = rng.choice(CONTENT[t])
    return " ".join(w) + rng.choice([" ", " ", ". "])
VOCAB = sorted({w for s in GENERIC + sum(SENT.values(), []) for w in tokens(s)})
