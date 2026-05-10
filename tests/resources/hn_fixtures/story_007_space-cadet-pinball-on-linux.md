---
id: 48082968
title: Space Cadet Pinball on Linux
url: https://brennan.io/2026/05/09/pinball-and-escrow/
score: 150
author: jandeboevrie
---

# Article Content

Space Cadet Pinball on Linux • Stephen Brennan
===============                               

*   [Stephen Brennan](https://brennan.io/)
*   [Blog](https://brennan.io/blog)
*   [Projects](https://brennan.io/projects)
*   [Resume](https://brennan.io/resume)

Space Cadet Pinball on Linux
============================

_Stephen Brennan • 09 May 2026_To my fellow Linux users who grew up using Windows XP: did you know, you can have Space Cadet Pinball on your Linux machine? This is not breaking news, but it’s exciting to me, and I’m the one who decides what I write about. So here’s your PSA!

Space Cadet Pinball was bundled with Windows XP, and growing up I played it a lot. As a result it holds a special place in my heart. I found that it was the most engaging game that was bundled with Windows. Solitaire was too mindless, and Freecell, Hearts, and Minesweeper were too complex and boring to me at that age. But pinball held my attention, and so I played it a lot[1](https://brennan.io/2026/05/09/pinball-and-escrow/#fn:1).

Anyway, somebody has gone to the effort of using a decompiler and reverse engineering tools to create source code, and then put in what I’d imagine is a lot of effort to make it playable on a lot of platforms! All that results in [this project on Github](https://github.com/k4zmu2a/SpaceCadetPinball). The easiest way to play on Linux is actually to use the Flatpak, which comes bundled with the original game resources from the Windows version. You can either install it with a GUI (e.g. KDE Discover) or install on the CLI:

```
flatpak install com.github.k4zmu2a.spacecadetpinball
```

That’s all you need to play & get a hit of nostalgia! I know there are [browser-based versions](https://pinball.alula.me/) available too, but I would rather have it installed on my computer directly.

### High(er) Resolution With Full Tilt Data

Graphics technology has come a long way since then, and the graphics are a bit rough at 480p. But fear not: another version of the game existed, called Full Tilt! Pinball. Its game data is capable of displaying at the massive screen resolution 1024x768! You can find this game data [on archive.org](https://archive.org/details/full_tilt_pinball) in a zip file.

Getting the flatpak version to use these data files is a bit tricky. The easiest way is:

1.  Ensure that you’ve run the game at least once prior to this, so that the data directory is created.
2.  Extract the downloaded zip file directly into your data directory:
    
    ```
    cd ~/.var/app/com.github.k4zmu2a.spacecadetpinball/data/SpaceCadetPinball
    unzip ~/Downloads/CADET.ZIP
    ```
    
3.  Delete (or, if you’re cautious, rename) the old data directory which is bundled with the app. Unfortunately this is necessary because the game searches multiple locations for data, but once it finds data files in one directory, it won’t continue looking for files in other locations.
    
    ```
    sudo rm -r $(flatpak info --show-location com.github.k4zmu2a.spacecadetpinball)/files/extra/Pinball
    ```
    
    You may not need the `sudo` call if your installation was per-user. Mine got installed to `/var/lib/flatpak` so I needed root.
    

It’s possible you’d need to repeat step 3 if the game gets updated. However, [the flatpak](https://flathub.org/en/apps/com.github.k4zmu2a.spacecadetpinball) hasn’t seen an update in over two years. I doubt one will happen, and if it does, it won’t be frequent.

### Random Notes

1.  If you want, you can keep the original files and merge them together so that you have the full set of both the original (referred to as “3DPB” for 3D Pinball in the game) and the new (Full Tilt) data. Then, the game will let you toggle between them if you’d like.
    
2.  The data files seem to have some impact on the game rules. For instance, in the original 3DPB version, the reentry lanes (and launch lanes) have lights which toggle as the ball passes over. In the Full Tilt version, the lights stay on (rather than toggling), making it easier to complete the set of lights and upgrade the associated set of bumpers. (Yes yes, I know I’m a nerd for noticing this.)
    
3.  Apparently, there was a game called “Marble Blast” which came pre-installed on some Macs in a roughly similar time period, which I know people developed similar relationships to growing up. Unlike this pinball game, the Marble Blast series grew, and there are newer versions available to play today.
    

### Bonus Thoughts

I think it’s great that this old game was beloved to enough people (and especially at least one very competent & motivated person) to do this work. Having (any) source code available makes this game portable to all sorts of platforms, which is really great. You can play this on Mac, Windows, Linux, and even Android & Nintendo Switch, apparently.

Personally, I would be happy to pay the original developers for their work on this game, and I understand that there’s some concern about the legality of downloading game data files, especially for the Full Tilt version of the game. After all, they are copyrighted art & data which was part of a commercial product. It seems like an unpopular opinion in today’s world, but I don’t advocate for piracy. Paying people for their work is important, even when it feels like you’re paying a faceless corporation. While I’d prefer things be created with a FOSS license, the world doesn’t always work that way. At the end of the day, I want people to be paid to create good things, because that’s how we get more good things!

On the other hand, I feel software preservation is an important goal too. Ideally, I’d like to see a world where proprietary software like this could be placed into some sort of [source code escrow](https://en.wikipedia.org/wiki/Source_code_escrow). As long as the original copyright holders are in the business of selling their product, their rights should be respected. But if they elect to stop selling it, I think that code should revert to a FOSS license that allows users to improve & maintain the software they use. This would help balance the rights of creators, users, and the goals of preservation.

* * *

1.  I also played another pinball game called 3D Ultra Pinball, but that came on a CD presumably for purchase. I have no idea whether my parents went out and bought it, or if it came in a cereal box. (Yes, game CDs did show up in cereal boxes sometimes.) [↩](https://brennan.io/2026/05/09/pinball-and-escrow/#fnref:1)
    

*   Share on:
*   [](https://www.facebook.com/sharer/sharer.php?u=https://brennan.io/2026/05/09/pinball-and-escrow/)
*   [](http://twitter.com/share?text=Space%20Cadet%20Pinball%20on%20Linux&url=https://brennan.io/2026/05/09/pinball-and-escrow/)
*   [](http://news.ycombinator.com/submitlink?u=https://brennan.io/2026/05/09/pinball-and-escrow/&t=Space%20Cadet%20Pinball%20on%20Linux)
*   [](https://www.reddit.com/submit?title=Space%20Cadet%20Pinball%20on%20Linux&url=https://brennan.io/2026/05/09/pinball-and-escrow/)

* * *

[Legal](https://brennan.io/legal) • [RSS](https://brennan.io/blog/rss.xml)  
  
[![Image 1: Creative Commons License](https://i.creativecommons.org/l/by-sa/4.0/88x31.png)](http://creativecommons.org/licenses/by-sa/4.0/)  
  
Stephen Brennan's Blog is licensed under a [Creative Commons Attribution-ShareAlike 4.0 International License](http://creativecommons.org/licenses/by-sa/4.0/)

# Comments

[s20n]: It&#x27;s ridiculous how accurate this recreation is to the original, it looks and feels identical.

The author was able to do this just decompiling the exe files, without looking at the original source code. Basically, completely blind.

So it goes without saying: The deaf, dumb and blind kid sure makes a mean pinball.
  [Randomno]: Just to note, Microsoft provides debug symbols for Pinball
  [giancarlostoro]: My understanding is you had to NOT look at the disassembled code for a project but have someone else do so and document what they see and that constitutes clean room. Course if I make Claude do the same thing… write a spec from disassembled code, that could work.
    [Randomno]: Yes this isn&#x27;t clean-room. Though none of these decompilation projects have been resolved in court yet. re3 (GTA3&#x2F;Vice City decompilation) developers were sued by Take Two but they settled out of court.
    [aykutseker]: Clean room needs an independent second party with their own intent. An AI rewrite probably doesn&#x27;t qualify, since its output traces directly to what it read.
    [andy81]: It&#x27;s crazy that license laundering is still the primary use case for LLMs.
[andai]: Cool! I checked out the GitHub:

[https:&#x2F;&#x2F;github.com&#x2F;k4zmu2a&#x2F;SpaceCadetPinball](https:&#x2F;&#x2F;github.com&#x2F;k4zmu2a&#x2F;SpaceCadetPinball)

It&#x27;s been ported to a whole bunch of consoles. There&#x27;s also a browser version!

[https:&#x2F;&#x2F;pinball.alula.me&#x2F;](https:&#x2F;&#x2F;pinball.alula.me&#x2F;)

Also, turns out Space Cadet Pinball is part of a bigger Maxis game I never heard of: *Full Tilt! Pinball.*

Also turns out we almost got DOOM bundled with Window 95! (GLUEM) but it was rejected: &quot;Can&#x27;t we just get a game of pinball or something like that?&quot; And here we are :)

[https:&#x2F;&#x2F;en.wikipedia.org&#x2F;wiki&#x2F;Full_Tilt!_Pinball#Development](https:&#x2F;&#x2F;en.wikipedia.org&#x2F;wiki&#x2F;Full_Tilt!_Pinball#Development)
[flossly]: I like the authors remark on &quot;source code FLOSS escrow&quot; at the bottom of the article.

It&#x27;s prolly hard to achieve legally, but the idea that a software is close source until it&#x27;s no longer sold then automatically becomes open source would attract me as a potential user&#x2F;buyer of the software: less lock-in in the worst-case scenario (being fully dependent on it wile company goes bust or decides to cancel the project).

Reminds me a bit of the [https:&#x2F;&#x2F;kde.org&#x2F;community&#x2F;whatiskde&#x2F;kdefreeqtfoundation&#x2F;](https:&#x2F;&#x2F;kde.org&#x2F;community&#x2F;whatiskde&#x2F;kdefreeqtfoundation&#x2F;)

&lt;&lt;The &quot;social contract&quot; ensuring Qt remains open-source is primarily maintained through the KDE Free Qt Foundation, established in 1998. This agreement guarantees that if The Qt Company ever fails to release an open-source version, or if the Qt project is neglected, the foundation has the right to release Qt under a BSD-style license.&gt;&gt;
  [anamexis]: It&#x27;s not quite FLOSS escrow, but source code escrow is somewhat common among big enterprise software contracts. There are companies that facilitate this, e.g. [https:&#x2F;&#x2F;www.escrowcompany.co&#x2F;source-code-escrow&#x2F;](https:&#x2F;&#x2F;www.escrowcompany.co&#x2F;source-code-escrow&#x2F;)
[unleaded]: The Full Tilt version also has multiball which is missing from the Windows version. Lock a ball by shooting into a wormhole where the two lights are the same color, lock 3 balls to start.

If you enjoy playing Space Cadet I would really recommend giving Visual Pinball a try. There are so many more pinball games better than Space Cadet, with amazing tables people have made for them all available for free. I think it&#x27;s Windows only though (*very*, tables are all scripted in VBScript and PinMAME is loaded as a COM object).

As an aside I tried to hack around with this and found out the programming for Space Cadet is pretty awful (not to disparage them or anything, it works). The state of the lights directly reflects the game state. (This is the cause of the bug where if you drain or start a mission while the rank-up light show is playing, you can skip a rank.)
  [jgtrosh]: I intuitively feel like more realistic games could be more fun, and that I might just have fondness for Space Cadet from growing up with it; but the more I played other pinball games the more I appreciate that space cadet is a simply great game to play, it feels great and there&#x27;s a great variety of things to keep you hooked.

I wish I could find another pinball game I enjoyed as much. The closest experiences I could find are Xenotitle and Demon&#x27;s Tilt but I found them harder to get into and get good at.

The next best thing imo is Yoku&#x27;s Island Express.
[diegomacario]: Last year we shipped a pinball game at Shopify that took some inspiration from Space Cadet. You can still play it here: [https:&#x2F;&#x2F;bfcm.shopify.com&#x2F;](https:&#x2F;&#x2F;bfcm.shopify.com&#x2F;)

Every year we ship a live visualization of our merchant&#x27;s sales on Black Friday. For a long time it was just a globe with arcs where each arc shows a real sale going from seller to buyer, but in the last few years we have been transforming the website into something more fun and interactive.

I found programming a pinball machine to be quite challenging. We were a team of 2 engineers and 1 artist and we worked on that project for about a month and a half. We wrote some notes on the process and put them in the desktop computer next to the pinball machine if anyone is curious about how things work.
[nh2]: I wish somebody had as a passion project or company to build Space Cadet into a real physical pinball table.
  [vunderba]: There have been a few attempts at this. I think the most well-known one is probably this one [1].

While we’re at it, I’d love to see a physical version of the seseame street pinbal table [2], though that one might be a bit more ambitious. :)

[1] - [https:&#x2F;&#x2F;spacecadetpinball.wordpress.com](https:&#x2F;&#x2F;spacecadetpinball.wordpress.com)

[2] - [https:&#x2F;&#x2F;www.youtube.com&#x2F;watch?v=JZshZp-cxKg](https:&#x2F;&#x2F;www.youtube.com&#x2F;watch?v=JZshZp-cxKg)
  [unleaded]: Many people have thought about this, IIRC it&#x27;s not physically possible to build because there is a lane that goes under a bumper (which in real life they extend down quite a bit) [https:&#x2F;&#x2F;files.catbox.moe&#x2F;pnaeri.png](https:&#x2F;&#x2F;files.catbox.moe&#x2F;pnaeri.png)
    [toast0]: Pop bumpers on an elevated&#x2F;overlay playfield seems like a nightmare in general, maintenance would be a big pain. I can&#x27;t think of a machine that has a pop like that, but my internal pinball database is getting pretty dusty.

You might be able to make the kickback lane work with a subway or maybe make the machine a widebody and go around the mess?
    [ahartmetz]: Assuming that it&#x27;s about moving the ball unseen (which makes it much easier) from the sink hole higher on the table to the apparent ejection hole and kicker low on the table.

One could have the ball go quite low below the table surface and then use some kind of mechanical kicker to get it up to table level again near the bottom. It&#x27;s possibly a unique problem, but seems to be much less work than building the rest of the table.
    [wileydragonfly]: Just put one pop bumper there, you could make it work
    [stavros]: Hm what&#x27;s the problem with that? I understand that the bumper extends down, but what else needs to be on the underside that makes this unbuildable?
  [wileydragonfly]: I suggested this to a Stern employee 21 years ago, which obviously went nowhere.  Back then they were trying to do a Halo machine, which also went nowhere.
[kowalski7cc]: Sooner or later I&#x27;ll split the game from data so the second part will be easier, allowing custom flatpaks to extend data. The flatpak has received updates especially for keeping an up-to-date runtime but the upstream game, however, has not and Flathub will only show appstream data for the update. You can see on the flatpak manifest repo that latest commit is 6 months old: [https:&#x2F;&#x2F;github.com&#x2F;flathub&#x2F;com.github.k4zmu2a.spacecadetpinb...](https:&#x2F;&#x2F;github.com&#x2F;flathub&#x2F;com.github.k4zmu2a.spacecadetpinball)
[thesuperbigfrog]: It is also available as a snap:

[https:&#x2F;&#x2F;snapcraft.io&#x2F;space-cadet-pinball](https:&#x2F;&#x2F;snapcraft.io&#x2F;space-cadet-pinball)
[TheAceOfHearts]: That reminds me, do skilled players actually use the tilt keys? I remember being confused for years as to the purpose of tilt keys because I hadn&#x27;t used a real pinball machine, and I can&#x27;t remember it nudging the ball enough to merit the risk.
  [toast0]: It&#x27;s been forever since I played space cadet, but skillful nudging is beneficial in many video pinballs. A little nudge here and there helps save balls from the drain and can help make some shots.
  [SapporoChris]: Yes tilting an actual pinball machine is very legitimate. On the other end, pinball machines have adjustable legs and the arcade owner will make adjustments to the machine to throw people off. Not daily, but when they notice someone is constantly earning free plays, they will take action. Any minor changes will cause the ball to take slightly different paths.
[adito]: I was wondering why newer OS doesn&#x27;t bundle games with their default installation anymore? Even on smartphone. I remember on old dumb phone (nokia I think), you can play snake and some racing game. It even has multiplayer via bluetooth.
  [RobotToaster]: Google play games comes with a offline copy of snake, solitaire, minesweeper, and a few others.  I&#x27;m not sure if that&#x27;s bundled with phones or not, and the games are kinda hidden.  I only found out about them because they come up if you try to search Google play without a connection.
  [morkalork]: I remember kids begging their parents to play Brick Breaker on their parents blackberries. Of course this was before young children having iPads was normalized
  [b112]: Please describe the precise ROI with $1M in research and studies, that will show an OS vendor will make a profit on such bundles.

(I can&#x27;t imagine any other reason why, except maybe bug reports)
[stavros]: Space Cadet wasn&#x27;t bundled with Windows, was it? It was included in Microsoft Plus! 98 but not Windows 98.
  [chungy]: It was actually part of Microsoft Plus! for Windows 95.  It wasn&#x27;t directly available for Windows 98 at all, but the Windows 98 install disc does include an INF file so you can install it, provided you have a copy of Plus! for Windows 95.

It was also included with Windows NT 4.0, Windows 2000, Windows Me, and Windows XP (both the original and x64 versions).  Finally removed in Vista to never return.
  [TazeTSchnitzel]: Things included with Plus! packs were often rolled into subsequent versions of Windows, and Pinball is such an example.
  [seba_dos1]: It was, but in NT 4.0, 2000, Me and XP.
  [GranPC]: It was bundled with XP.
[andreapaiola]: Is it legal?
[eterm]: I&#x27;m always surprised at the nostalgia for Space Cadet Pinball.

Perhaps it was just chance that I grew up playing what seemed like a much better pinball game ( Hyper-3D Pinball, aka Tilt!* ), but I was always underwhelmed by Space Cadet Pinball on windows.

In reality they&#x27;re both pretty similar, I just happened to play a lot of one before the other, but the full screen DOS experience was much richer than what felt like a much more flat and less 3D windows experience.

You can see some Hyper-3D Pinball &#x2F; Tilt! gameplay here: [https:&#x2F;&#x2F;www.youtube.com&#x2F;watch?v=q9ufwSkB0XQ](https:&#x2F;&#x2F;www.youtube.com&#x2F;watch?v=q9ufwSkB0XQ)

* Not to be confused with &quot;Full Tilt!&quot;, from which space cadet pinball comes from.
  [tosti]: I loved playing Epic Pinball and especially the music. Exactly the kind of sound I enjoy. I collected mod files on floppies as a kid.

Other pinball games are bland and boring to me.
  [ahartmetz]: Pinball Dreams first on a friend&#x27;s Amiga and then my PC for me, later Pro Pinball. Space Cadet was hopeless garbage in comparison. Space Cadet had a boring table, much worse graphics and sound, and terrible ball physics.

I still applaud the Linux version for its hack value :)
  [MetaWhirledPeas]: Yeah the Pro Pinball series cstarted arriving around the same time as Windows 95. I guess people liked the Windows game because it was just a few clicks away.
  [andrepd]: It&#x27;s really no surprise: it&#x27;s a game that was pre-installed on hundreds of millions of computers. That&#x27;s it. For people of a certain age it&#x27;s very very likely they have played it, at least a bit.
  [the__alchemist]: I was a fan of &quot;3D Ultra Pinball&quot;. You have to keep smacking that glider!
  [peddling-brink]: Some of us only had pinball. My parents didn’t buy games, so I got what was included.
