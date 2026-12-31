"""Hand-labelled (domain, example title) pairs. Small on purpose and easy to extend."""

_RAW = {
    "Programming": """
github.com|Pull requests and repository issues
gitlab.com|Merge request pipeline for the project
stackoverflow.com|How to fix a null pointer exception in Java
leetcode.com|Binary tree traversal coding problem
codeforces.com|Contest round problem set
hackerrank.com|Practice coding challenges in SQL
docs.python.org|Python standard library reference
developer.mozilla.org|JavaScript array methods web API
npmjs.com|Package install and version history
pypi.org|Python package index project release
hub.docker.com|Official container image tags
codepen.io|Front end code editor demo
replit.com|Online compiler and IDE
bitbucket.org|Repository commits and branches
readthedocs.io|API documentation for the library
codechef.com|Programming contest submissions
""",
    "Learning": """
coursera.org|Online course lecture on machine learning
udemy.com|Complete bootcamp course video lessons
edx.org|University course enrolment and syllabus
nptel.ac.in|Engineering lecture series for students
khanacademy.org|Linear algebra lesson and practice
geeksforgeeks.org|Data structures tutorial with examples
w3schools.com|HTML tutorial for beginners
kaggle.com|Learn pandas course exercises
arxiv.org|Research paper abstract on neural networks
wikipedia.org|Encyclopedia article on operating systems
tutorialspoint.com|Computer networks tutorial notes
freecodecamp.org|Learn to code certification lessons
byjus.com|Study material and exam preparation
brilliant.org|Interactive maths and science lessons
scholar.google.com|Academic citations and journal articles
ocw.mit.edu|Open courseware lecture notes and assignments
""",
    "Productivity": """
docs.google.com|Project report document editing
drive.google.com|My files and shared folders
calendar.google.com|Meeting schedule and reminders
notion.so|Workspace planner and task notes
trello.com|Kanban board with task cards
asana.com|Team project tasks and deadlines
todoist.com|Today to do list
evernote.com|Saved notes and notebooks
overleaf.com|LaTeX document editor resume
figma.com|Design file and prototype
canva.com|Create a presentation design
office.com|Word Excel and PowerPoint online
dropbox.com|File storage and sync folder
miro.com|Collaborative whiteboard planning
jira.atlassian.com|Sprint backlog and ticket status
sheets.google.com|Spreadsheet budget tracker
""",
    "Communication": """
mail.google.com|Inbox unread email messages
outlook.live.com|Mail inbox and compose
web.whatsapp.com|Chat messages and groups
slack.com|Team channel messages
teams.microsoft.com|Meeting chat and calls
zoom.us|Join video meeting
meet.google.com|Video call with the team
web.telegram.org|Messenger chats and channels
discord.com|Server text and voice channels
mail.yahoo.com|Email folders and drafts
proton.me|Encrypted email inbox
webex.com|Online conference meeting room
skype.com|Calls and instant messaging
mail.zoho.com|Business email inbox
""",
    "Social Media": """
instagram.com|Reels stories and followers feed
facebook.com|News feed friends and posts
x.com|Home timeline posts and reposts
twitter.com|Trending topics and tweets
reddit.com|Popular posts and comment threads
snapchat.com|Snaps and friend stories
pinterest.com|Pins and inspiration boards
tumblr.com|Blog feed reblogs
linkedin.com|Professional network feed and connections
quora.com|Answers and followed spaces
threads.net|Follow people and view posts
tiktok.com|For you short video feed
sharechat.com|Status videos and trending posts
mastodon.social|Federated social timeline
""",
    "Entertainment": """
youtube.com|Music video and funny clips
netflix.com|Watch TV series and movies
primevideo.com|Stream movies and shows
hotstar.com|Live cricket match streaming
spotify.com|Playlist songs and albums
twitch.tv|Live game stream
jiocinema.com|Watch matches and episodes
imdb.com|Movie ratings cast and trailers
steampowered.com|Buy and play games
chess.com|Play online chess match
crazygames.com|Free browser games
soundcloud.com|Listen to tracks and remixes
gaana.com|Hindi songs music player
9gag.com|Memes and viral videos
""",
    "Shopping": """
amazon.in|Buy headphones add to cart
amazon.com|Deals orders and shopping cart
flipkart.com|Mobile offers and discounts
myntra.com|Fashion clothing sale for men and women
ajio.com|Shop shoes and apparel
meesho.com|Low price products online shopping
ebay.com|Auction listings buy now
etsy.com|Handmade gifts shop
nykaa.com|Beauty products offers
swiggy.com|Order food delivery from restaurants
zomato.com|Restaurant menu and order online
bigbasket.com|Grocery basket and delivery
snapdeal.com|Daily deals on products
croma.com|Electronics store price and checkout
""",
    "News": """
bbc.com|World news headlines
cnn.com|Breaking news and politics
thehindu.com|National news and editorial
indiatimes.com|Latest headlines today
ndtv.com|Live news updates India
reuters.com|Markets and world reporting
theguardian.com|Opinion and international news
indianexpress.com|Explained current affairs
hindustantimes.com|City news and elections
techcrunch.com|Startup funding technology news
theverge.com|Tech news and reviews
economictimes.com|Stock market business news
livemint.com|Economy and companies news
aljazeera.com|Global news coverage
""",
    "Search": """
google.com|Search results
bing.com|Web search results page
duckduckgo.com|Private search results
search.yahoo.com|Search results for your query
search.brave.com|Independent search engine results
ecosia.org|Search the web
startpage.com|Anonymous search results
yandex.com|Search images and web
baidu.com|Search engine query
perplexity.ai|Answer engine search
""",
}

EXAMPLES: list[tuple[str, str, str]] = [
    (*line.split("|", 1), category)
    for category, block in _RAW.items()
    for line in block.strip().splitlines()
]
DOMAIN_RULES: dict[str, str] = {domain: category for domain, _, category in EXAMPLES}
