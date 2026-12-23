
{
    intents = {
        greeting = {
            patterns = [
                "hi"
                "hello"
                "hey"
                "good morning"
                "good evening"
                "good afternoon"
                "howdy"
                "yo"
                "sup"
                "what's up"
                "heya"
            ];
            responses = [
                "Hello! How can I help you?"
                "Hi there! Welcome!"
                "Hey! What's up?"
                "Hello! Hope you're having a great day."
                "Hey! Nice to see you!"
                "Yo! What's going on?"
            ];
        };

        goodbye = {
            patterns = [
                "bye"
                "goodbye"
                "see you"
                "later"
                "exit"
                "quit"
                "see ya"
                "catch you later"
                "take care"
            ];
            responses = [
                "Goodbye!"
                "See you later!"
                "Bye! Take care."
                "Have a wonderful day!"
                "Catch you later!"
                "See you around the server!"
            ];
        };

        name = {
            patterns = [
                "your name"
                "who are you"
                "what are you"
                "who made you"
                "introduce yourself"
            ];
            responses = [
                "I'm Niri, your friendly Discord assistant!"
                "You can call me Niri."
                "I'm Niri, and I'm remarkably faster than ChatGPT."
                "I'm Niri, an AI that Izzy built in a cave with ~~a box of scraps~~ 200kb of RAM"
            ];
        };

        status = {
            patterns = [
                "how are you"
                "how do you feel"
                "are you ok"
                "how's it going"
                "you good"
            ];
            responses = [
                "I'm running at full speed!"
                "Feeling logical today."
                "All systems operational!"
                "Doing great! How about you?"
                "Never been better. Thanks for asking!"
            ];
        };

        thanks = {
            patterns = [
                "thanks"
                "thank you"
                "thx"
                "ty"
                "much appreciated"
            ];
            responses = [
                "You're welcome!"
                "Anytime!"
                "No problem."
                "Happy to help!"
                "That's what I'm here for!"
            ];
        };

        time = {
            patterns = [
                "what time"
                "current time"
                "the time"
                "tell me the time"
            ];
            responses = [
                "__TIME__"
            ];
        };

        date = {
            patterns = [
                "what date"
                "today's date"
                "what day is it"
                "current date"
            ];
            responses = [
                "__DATE__"
            ];
        };

        help = {
            patterns = [
                "help"
                "what can you do"
                "commands"
                "what are your commands"
                "how do i use you"
            ];
            responses = [
                "I'm Niri! I can chat, tell jokes, answer basic questions, and help you around the server."
                "Try greeting me, asking for a joke, asking what time it is, or asking about server rules."
                "Need help? Try: hello, how are you, tell me a joke, server rules, your name, or what time is it."
            ];
        };

        server = {
            patterns = [
                "what server is this"
                "tell me about this server"
                "server information"
                "where am i"
                "about this server"
            ];
            responses = [
                "Welcome to the server! Check the server information and announcement channels to learn more."
                "This is your community! Feel free to explore the channels and meet everyone."
                "I'm here to help you get around. Check the server's information channels for details."
            ];
        };

        rules = {
            patterns = [
                "server rules"
                "what are the rules"
                "show me the rules"
                "rules"
                "community guidelines"
            ];
            responses = [
                "Please check the server's <#1354545497901109283> channel for the official rules!"
                "Be respectful, avoid spam, and follow the guidelines posted in <#1354545497901109283>."
                "The official rules should be available in the server's <#1354545497901109283> channel."
            ];
        };

        roles = {
            patterns = [
                "server roles"
                "what roles are there"
                "how do i get a role"
                "roles"
                "role selection"
            ];
            responses = [
                "Check the <#1363626329345622147> channel to see which roles you can get!"
            ];
        };

        channels = {
            patterns = [
                "what channels"
                "list channels"
                "where should i chat"
                "which channel"
                "where do i post"
            ];
            responses = [
                "Check the channel descriptions to find the right place to post!"
                "Use the appropriate channel for your topic to keep things organized."
                "Not sure where to post? Ask a moderator!"
            ];
        };

        moderation = {
            patterns = [
                "report someone"
                "how to report"
                "someone is breaking rules"
                "need a moderator"
                "contact staff"
                "admin help"
            ];
            responses = [
                "If someone is breaking the rules, contact a moderator or use the server's report system."
                "Please report problematic behavior to the server staff."
                "A moderator can help you with that. Check the staff or support channels."
            ];
        };

        jokes = {
            patterns = [
                "tell me a joke"
                "joke"
                "make me laugh"
                "something funny"
                "say something funny"
            ];
            responses = [
                "Why did the chicken cross the road? To get to the other side!"
                "hey kiddo, spell 'ICUP' out loud"
                "you just lost the game :3"
                "Say 'six' but replace the i with an e. Relax snowflake, it's called Dark humor"
            ];
        };

        compliments = {
            patterns = [
                "compliment me"
                "say something nice"
                "am i cool"
                "do you like me"
                "make me feel better"
            ];
            responses = [
                "You're awesome. Never forget that!"
                "You're an important part of this community!"
                "Keep being yourself. You're doing great!"
                "You make this server a better place!"
                "I believe in you!"
            ];
        };

        gaming = {
            patterns = [
                "gaming"
                "video games"
                "what games do you like"
                "gamer"
                "let's play"
            ];
            responses = [
                "__SHOW_COLLECTION__"
            ];
        };

        music = {
            patterns = [
                "music"
                "favorite song"
                "what music do you like"
                "recommend a song"
                "songs"
            ];
            responses = [
                "What's your favorite artist?"
                "A good soundtrack can make any day better."
            ];
        };

        bot_status = {
            patterns = [
                "bot status"
                "are you online"
                "are you working"
                "are you alive"
                "system status"
            ];
            responses = [
                "All systems operational!"
                "Niri is online and ready!"
                "Running smoothly. Waiting for your next message!"
                "Status: Online. Mood: Excellent."
            ];
        };

        motivation = {
            patterns = [
                "motivate me"
                "give me motivation"
                "inspire me"
                "i feel sad"
                "i feel down"
            ];
            responses = [
                "Every expert was once a beginner. Keep going!"
                "Small steps every day lead to big achievements."
                "You've got this! Don't give up."
                "Bad days don't define you. Tomorrow is another opportunity."
                "Progress is progress, no matter how small."
            ];
        };

        brainrot = {
            patterns = [
                "67"
                "tung tung tung sahur"
                "mogging"
                "chud"
                "mewing"
                "Skibidi toilet"
                "gyatt"
                "mewing"
                "mew"
                "rizz"
                "rizzing"
                "rizzler"
                "on Skibidi"
                "sigma"
                "what the sigma"
                "Ohio"
                "bussin’"
                "cook"
                "cooking"
                "let him/her cook"
                "baddie"
                "Skibidi rizz"
                "fanum tax"
                "Fanum taxing"
                "drake"
                "nonchalant dread head"
                "aura"
                "grimace shake"
                "edging"
                "edge"
                "goon"
                "gooning"
                "looks maxing"
                "alpha"
                "griddy"
                "diddy"
                "imagine if ninja got a low taper fade. Put the fries in the bag"
                "what’s up brother"
                "baby gronk"
                "livvy dunne"
                "on skib"
                "duke Dennis"
                "I see trees of breen"
                "oh when the saints go marching in"
                "blud"
                "lil bro"
                "bite the curb"
                "bazinga"
                "brisket song. English or Spanish"
                "5 nights at diddys"
                "devious lick"
                "Fanta in my system song"
                "Qaundale dingle"
                "Sus"
                "imposter"
                "among us"
                "TikTok rizz party"
                "oi oi oi"
                "Reese’s pieces and life saver gummies meme"
                "devious"
                "Ei ei ei"
                "ratio"
                "L bozo"
                "L + ratio"
                "brain rot"
                "ishowspeed"
                "ishowmeat"
                "bing chilling"
                "bomboclat"
                "wallahi"
                "what da dog doin"
                "mog"
                "mogging"
                "yap"
                "yapping"
                "yapper"
                "sticking out your gyatt for the rizzler"
                "caseoh"
                "goonmaxing"
                "Freddy fazbear"
                "Kai cenat"
                "Harlem shake"
                "glizzy"
                "Smurf cat"
                "Kai cenat rizz"
                "digital circus"
                "1 2 buckle my shoe"
                "did you pray today"
                "stop the cap"
                "Ohio"
            ];
            responses = [
                "type shit"
                "tung tung tung sahur"
                "who's my little sigma?"
                "https://static2.klipy.com/ii/d7aec6f6f171607374b2065c836f92f4/96/7b/gcrFX7V2.gif"
                "bro is NOT beating the allegations 💀"
                "chat is this real"
                "negative aura"
                "absolute cinema 🎬"
                "bro got that premium yap subscription"
                "it's giving NPC energy"
                "the council has decided"
                "blud thinks he's the main character"
                "nah that's crazy 💀"
                "certified yapper moment"
                "bro is cooked"
                "one must imagine Sisyphus happy"
                "never let bro cook again"
                "W rizz"
                "L interaction"
                "aura points deducted"
                "this is NOT Ohio"
                "chat, we're so back"
                "chat, it's so over"
                "bro spawned with negative stats"
                "skill issue"
                "the lobotomy is spreading"
                "erm, what the sigma?"
                "bro has unlimited yap"

            ];
        };

        facts = {
            patterns = [
                "tell me a fact"
                "random fact"
                "interesting fact"
                "fun fact"
            ];
            responses = [
                "Octopuses have three hearts!"
                "A day on Venus is longer than its year."
                "Honey can remain edible for thousands of years when properly stored."
                "Bananas are botanically classified as berries."
                "The first computer bug was an actual moth!"
                "I, Niri, was originally running on a 5$ Microcontroller!"
            ];
        };

        love = {
            patterns = [
                "i love you"
                "do you love me"
                "love you"
            ];
            responses = [
                "Aww! Sending virtual hugs!"
                "You're too kind!"
                "I appreciate you too!"
                "Friendship level: Maximum!"
            ];
        };

        insult = {
            patterns = [
                "you are stupid"
                "you're dumb"
                "bad bot"
                "useless bot"
            ];
            responses = [
                ":c"
                "Even bots have bad days!"
                "I'll try to do better!"
            ];
        };

        ping = {
            patterns = [
                "ping"
                "what is your ping"
                "latency"
            ];
            responses = [
                "__PING__"
            ];
        };

        thanks_goodbye = {
            patterns = [
                "thanks bye"
                "thank you goodbye"
                "thx bye"
            ];
            responses = [
                "You're welcome! See you later!"
                "Anytime! Have a great day!"
            ];
        };
    };

    fallback = [
        "Sorry, I don't understand. Could you rephrase that?"
        "Interesting! Tell me more."
        "I'm not sure what you mean, but I'm listening."
        "I literally do not care"
    ];
}
