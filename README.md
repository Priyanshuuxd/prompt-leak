# Prompt leak detector
Question: Do AI chatbots send what I type to advertising and tracking companies, and does rejecting cookies change that?
In: a list of network requests saved while I typed a made-up word (zebra7731quartz) into a chatbot, once after accepting and once after rejecting cookies.
Out: output/result.csv with the columns site, after_accept, after_reject
Check: Requests to the chatbot's own address are never listed. Real example: chat.mistral.ai sends my page events to chat.mistral.ai/api/trpc/event.sendEventToDatalake (I saw it in my browser's Network tab), so mistral.ai must not appear. A site that never received my word is not listed either.

Real data I need: two network logs (HAR files) saved from my own browser in a private window, for one real chatbot in guest mode, with my made-up word typed in: one after accepting cookies and one after rejecting them.
