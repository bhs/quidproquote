"""Writes picks.json: the hand-made inputs of the five pairings (who, which words, which donor page).

Everything in it is a pointer or a short excerpt of a public page; build.py checks the transcript words and recomputes
the money from the city's export, so a wrong pointer fails there rather than in the findings.
"""
import json

RET = '2026-12-11'



def meeting(date, clip, event, item, title, start, minutes_url):
    return {
        'date': date, 'granicus_clip': clip, 'legistar_event': event, 'agenda_item': item, 'agenda_item_title': title,
        'scheduled_start': '1:30 PM (Legistar EventTime)', 'minutes_regular_session_start': start,
        'minutes_url': minutes_url,
        'video_page': 'https://sanjose.granicus.com/MediaPlayer.php?view_id=52&clip_id=%s' % clip,
        'meeting_page': 'https://sanjose.legistar.com/MeetingDetail.aspx?LEGID=%s&GID=317&G=920296E4-80BE-4CA2-A78F-32C5EFCF78AF' % event,
    }

picks = [
 {
  'id': 'ortiz-ifpte-local-21', 'official': 'Peter Ortiz', 'role': 'Councilmember, District 5',
  'meeting': meeting('2026-04-07', '15534', '7616', '8.4', 'Lower Income Voucher and Equity Program Amendment', '1:32 p.m.', 'https://sanjose.legistar.com/View.ashx?M=M&ID=1345652&GUID=D7505548-B4C0-41B2-93DD-32A0D6BFA4B6&G=920296E4-80BE-4CA2-A78F-32C5EFCF78AF'),
  'quote': {'clip': '15534', 'first_turn': "I just want to start out by saying I appreciate my colleague's interest in advocating", 'turns': 4,
            'cue_text': "We'll go to Councilmember Ortiz.", 'cue_back': 6},
  'credit': {'doubt': 'low', 'basis': [
      'Chair\'s call-on in the captions: "We\'ll go to Councilmember Ortiz." followed by "Thank you." and "Mayor."',
      'The minutes of the meeting record Ortiz as seconder of the motion on item 8.4 and name the memorandum "authored by Councilmember Ortiz".',
      'The captions\' own wording, "my colleague\'s interest", fits a member answering the memo debate.'],
      'roster': 'Minutes of 2026-04-07 list Ortiz present; D5 member per the Santa Clara County Registrar roster.'},
  'donor': {'name': 'IFPTE Local 21 (International Federation of Professional and Technical Engineers, Local 21)',
            'filed_as': ['International Federation of Professional and Technical Engineers- Local 21 Tj Anthony PAC Fund'],
            'cmte_ids': ['881248'], 'name_patterns': ['Professional and Technical Engineers'],
            'tie': 'Recognised by the committee id 881248 and by name only; the filing names the PAC, the pages name the union.',
            'related_not_summed': ['American Federation of State County Municipal Employees Local 101 (committee 821697, the union of the city\'s MEF unit), $700 received 2025-12-30 (filing 21801, filed 2026-02-02), received by the same committee from a different union; the captions\' "IFP, T and MF" is (my reading) IFPTE and MEF']},
  'priority': [
      {'org': 'IFPTE Local 21 (listed by the City of San José as party to its CAMP bargaining talks)', 'kind': 'union proposal listed on the city\'s labor-relations page',
       'url': 'https://www.sanjoseca.gov/your-government/departments-offices/office-of-the-city-manager/employee-relations/labor-relations-information/bargaining-units-labor-contract-info/camp',
       'page_date': '2026-05-28 (latest listing of the proposal; first listed 2026-04-22)', 'retrieved': RET, 'read_as': 'text of the city page as returned in a search result; the proposal document itself was not read',
       'excerpt': 'IFPTE Proposal #28 - Contracting Out (dated May 28, 2026)'},
      {'org': 'IFPTE Local 21', 'kind': 'press release', 'url': 'http://www.prnewswire.com/news-releases/tentative-agreement-marks-progress-toward-protecting-san-joses-public-services-302903186.html',
       'page_date': '2026-10-09', 'retrieved': RET, 'read_as': 'page text',
       'excerpt': "workers' priorities, such as AI guardrails and employee retention"}],
  'highlight': ['contracting out'],
  'reading': {'in_common': 'Both name contracting out of city work: the speaker as something frontline units want protection from, the union as the subject of its own bargaining proposal.',
              'differs': 'The city's page lists the proposal by title only, first dated 2026-04-22 (15 days after the remarks) and again 2026-05-28 with an attachment titled Assembly Bill No. 339; the text of the proposal was not read, so what the union asks on contracting out is not known; the union\'s press release speaks of AI guardrails and retention, not of the housing programme the remarks were made about; the first gift (2026-03-02) predates the remarks and the second (2026-09-05) follows them.'},
 },
 {
  'id': 'ortiz-building-trades-council', 'official': 'Peter Ortiz', 'role': 'Councilmember, District 5',
  'meeting': meeting('2026-11-17', '15918', '8124', '8.1', 'Pause on Data Center and Large Energy Use Project Approvals and Develop Urgency Ordinances', '1:34 p.m.', 'https://sanjose.legistar.com/View.ashx?M=M&ID=1427102&GUID=37A5F823-E6C9-4107-A62A-D0C631E299B3&G=920296E4-80BE-4CA2-A78F-32C5EFCF78AF'),
  'quote': {'clip': '15918', 'first_turn': "We're talking about what should become some of the strongest environmental and labor standards", 'turns': 3,
            'cue_text': 'So let me turn now to Council Member Ortiz.', 'cue_back': 9},
  'credit': {'doubt': 'low', 'basis': [
      'Chair\'s call-on in the captions: "So let me turn now to Council Member Ortiz." then "We\'ll continue." and "Thank you, mayor."',
      'The minutes list "Mayor, Cohen, Candelas, Ortiz & Campos" as the memorandum\'s authors, and the speaker thanks "my colleagues for their partnership on this memorandum".'],
      'roster': 'Minutes of 2026-11-17 record 10 members voting and Foley absent; Ortiz was re-elected on 2026-11-03 and holds the seat until the new term starts.'},
  'donor': {'name': 'Santa Clara & San Benito Counties Building and Construction Trades Council',
            'filed_as': ['Santa Clara & San Benito Counties Building and Construction Trades Council Political Action Committee'],
            'cmte_ids': ['743618'], 'name_patterns': ['Building and Construction Trades Council'],
            'tie': 'Recognised by the committee id 743618 and by the council\'s name in the filing; the op-ed names its executive director.', 'related_not_summed': []},
  'priority': [
      {'org': 'Santa Clara & San Benito Counties Building & Construction Trades Council (David Bini, executive director, author)', 'kind': 'op-ed in San José Spotlight',
       'url': 'https://sanjosespotlight.com/op-ed-san-jose-can-set-the-countrys-strongest-data-center-standards/', 'page_date': '2026-12-05', 'retrieved': RET, 'read_as': 'page text',
       'excerpt': "San Jose can set the country's strongest data center standards"},
      {'org': 'Santa Clara & San Benito Counties Building & Construction Trades Council', 'kind': 'organisation home page', 'url': 'https://www.scbtc.org/',
       'page_date': 'undated', 'retrieved': RET, 'read_as': 'page text',
       'excerpt': 'issues that matter to the construction industry, such as Project Labor Agreements, Responsible Contracting, Safety & Training'}],
  'highlight': ['strongest', 'standards', 'labor'],
  'reading': {'in_common': 'Both speak of the strongest standards for data centers with a labour element: the remarks name "labor standards" and "a PLA agreement"; the council\'s page names Project Labor Agreements and its op-ed backs the draft standards.',
              'differs': 'The op-ed is dated 18 days after the remarks, and the remarks also cover environmental protections, community benefits and an affordability fund that the council\'s texts do not mention. All three gifts (2026-03-16, 2026-03-26, 2026-09-19) precede the remarks.'},
 },
 {
  'id': 'cohen-sj-police-officers-association', 'official': 'David Cohen', 'role': 'Councilmember, District 4',
  'meeting': meeting('2026-04-07', '15534', '7616', '8.4', 'Lower Income Voucher and Equity Program Amendment', '1:32 p.m.', 'https://sanjose.legistar.com/View.ashx?M=M&ID=1345652&GUID=D7505548-B4C0-41B2-93DD-32A0D6BFA4B6&G=920296E4-80BE-4CA2-A78F-32C5EFCF78AF'),
  'quote': {'clip': '15534', 'first_turn': "Just just briefly, I want to I know there's I heard some questions", 'turns': 3,
            'cue_text': 'Councilmember Cohen.', 'cue_back': 3},
  'credit': {'doubt': 'low', 'basis': [
      'Chair\'s call-on in the captions: "Councilmember Cohen." followed by "Yeah, thank you."',
      'The speaker says "why I signed on to this memo"; the minutes list "Casey, Cohen, Ortiz, and Candelas" as the memorandum\'s authors for item 8.4.'],
      'roster': 'Minutes of 2026-04-07 list Cohen present; D4 member per the Santa Clara County Registrar roster.'},
  'donor': {'name': "San Jose Police Officers' Association",
            'filed_as': ["San Jose Police Officers' Association PAC"], 'cmte_ids': ['951339'], 'name_patterns': ["Police Officers' Association"],
            'tie': 'Recognised by the committee id 951339; the spokesperson quoted by the newspaper speaks for the association.', 'related_not_summed': []},
  'priority': [
      {'org': "San Jose Police Officers' Association (spokesperson Tom Saggau, quoted by San José Spotlight)", 'kind': 'statement quoted in a news report',
       'url': 'https://sanjosespotlight.com/divided-san-jose-council-approves-police-housing-preference/', 'page_date': '2026-04-09', 'retrieved': RET, 'read_as': 'page text (full article)',
       'excerpt': 'this type of program will only help ensure there are enough officers to try and keep our city safe'}],
  'highlight': ['police'],
  'reading': {'in_common': 'Both concern the police housing preference on the same agenda item: the association welcomed it, the remarks explain why the speaker signed the memo.',
              'differs': 'The remarks doubt that the measure will "do all that much" for the police department, so they are not an endorsement. The association\'s gift (receipt dated 2026-04-24) follows the remarks of 2026-04-07 by 17 days.'},
 },
 {
  'id': 'doan-iaff-local-230', 'official': 'Bien Doan', 'role': 'Councilmember, District 7',
  'meeting': meeting('2026-03-17', '15491', '7613', '3.3', 'Approval of the Fiscal Year 2026-2027 Mayor\'s March Budget Message', '1:34 p.m.', 'https://sanjose.legistar.com/View.ashx?M=M&ID=1345648&GUID=4B6342C5-5EB8-450A-8C19-6802C635880E&G=920296E4-80BE-4CA2-A78F-32C5EFCF78AF'),
  'quote': {'clip': '15491', 'first_turn': "That said, I'm a little bit disappointed in the emergency medical response program", 'turns': 2,
            'cue_text': 'Councilmember Doan.', 'cue_back': 9},
  'credit': {'doubt': 'low', 'basis': [
      'Chair\'s call-on in the captions: "Councilmember Doan." followed by "Thank you mayor."',
      'The minutes record Doan moving the Mayor\'s revised memorandum on item 3.3 and voting no on the paramedicine-funding vote (8-3, Noes: Doan, Candelas, Campos), which is the subject of the remarks.'],
      'roster': 'Minutes of 2026-03-17 list Doan present; D7 member per the Legistar roster.'},
  'donor': {'name': 'San Jose Fire Fighters, IAFF Local 230',
            'filed_as': ['San Jose Local 230 Firefighters PAC'], 'cmte_ids': [], 'name_patterns': ['Local 230 Firefighters'],
            'tie': 'By name only: the filing carries no committee id for the giver; the pages name the union as "San Jose Fire Fighters Local 230" and "IAFF Local 230". Ortiz\'s committee has a separate row from "San Jose Firefighters, IAFF Local 230 Political Action Committee", not counted here.',
            'related_not_summed': []},
  'priority': [
      {'org': 'IAFF Local 230 (Jerry May, president, co-author)', 'kind': 'op-ed in San José Spotlight', 'url': 'https://sanjosespotlight.com/op-ed-san-jose-can-set-the-countrys-strongest-data-center-standards/',
       'page_date': '2026-12-05', 'retrieved': RET, 'read_as': 'page text',
       'excerpt': "Budget issues have forced cuts to public services and safety needs, like the fire department's Hazardous Incident Team."}],
  'highlight': ['fire department'],
  'reading': {'in_common': 'Both treat the fire department\'s budget as a public-safety priority.',
              'differs': 'The op-ed is about data-center standards and mentions the fire cuts in passing, and is dated almost nine months after the remarks; the remarks are about the emergency medical response programme in the March budget message. The gift (2026-04-22) follows the remarks of 2026-03-17.'},
 },
 {
  'id': 'kamei-build-jobs-pac', 'official': 'Rosemary Kamei', 'role': 'Councilmember, District 1',
  'meeting': meeting('2026-03-24', '15505', '7614', '8.3', 'Multifamily Housing Incentive Program Residential Tax and Fee Waiver for the El Paseo de Saratoga Development Located at 1777 Saratoga Avenue', '1:30 p.m.', 'https://sanjose.legistar.com/View.ashx?M=M&ID=1345649&GUID=B26FC7E6-18F8-4E13-AAFC-93769EBFE914&G=920296E4-80BE-4CA2-A78F-32C5EFCF78AF'),
  'quote': {'clip': '15505', 'first_turn': 'And this demonstrates that, in fact, you know, the incentives', 'turns': 4,
            'cue_text': 'Thank you, Council member Kamei.', 'cue_back': 6},
  'credit': {'doubt': 'medium', 'basis': [
      'The captions\' cue is "Thank you, Council member Kamei." followed by "Thank you so much." A thank-you can close a speaker\'s turn as well as call the next one, which is why the doubt is not low.',
      'The speaker ends "I\'d like to move the item"; the minutes record the motion on item 8.3 as "Upon motion by Councilmember Rosemary Kamei, seconded by Councilmember Bien Doan", and the item is in Council District 1.',
      'The reply opens "Thank you so much", which is how 18 of the 48 turns that follow a call-on for Kamei in the 2026 council transcripts open (a weak habit, not proof).'],
      'roster': 'Minutes of 2026-03-24 list Kamei present (Mahan absent); D1 member per the Santa Clara County Registrar roster.'},
  'donor': {'name': 'Build Jobs PAC (BIA | Bay Area, the Building Industry Association of the Bay Area)',
            'filed_as': ['Build Jobs PAC'], 'cmte_ids': ['761102'], 'name_patterns': ['Build Jobs PAC'],
            'tie': 'Recognised by the committee id 761102 and the name; BIA | Bay Area\'s page names "Build Jobs PAC" as its committee but does not print the id, and Digital Democracy lists "Build Jobs PAC, Sponsored by Building Industry Assoc. of the Bay Area" (search extract).',
            'related_not_summed': ['The Schoennauer Company, $500 on 2025-12-17 (an own-name business giver); the minutes list Erik Schoennauer as the only public commenter on this item']},
  'priority': [
      {'org': 'BIA | Bay Area (Build Jobs PAC page)', 'kind': 'organisation page', 'url': 'https://www.biabayarea.org/build-jobs-pac', 'page_date': 'undated', 'retrieved': RET, 'read_as': 'page text',
       'excerpt': 'to support candidates and issues that advance pro-housing policies'}],
  'highlight': ['housing'],
  'reading': {'in_common': 'Both favour housing production incentives: the remarks say the incentive programmes "have worked" and name housing production; the PAC says it backs candidates and issues that advance pro-housing policies.',
              'differs': 'The PAC page is general and undated and does not mention San José, a fee waiver or this project. The gift (2026-05-14) follows the remarks of 2026-03-24 by seven weeks, and the item was a routine waiver that passed 10-0-1.'},
 },
]
COMMITTEES = {
    'Peter Ortiz': ('1480385', 'own committee (candidate committee carrying the official\'s name, District 5 council 2026)'),
    'David Cohen': ('1487288', 'own committee for a different office (State Senate District 10, 2026) carrying the official\'s name; it files on San José\'s system'),
    'Bien Doan': ('1484291', 'own committee (candidate committee carrying the official\'s name, District 7 council 2026)'),
    'Rosemary Kamei': ('1484661', 'own committee (candidate committee carrying the official\'s name, District 1 council 2026)'),
}
for p in picks:
    fid, kind = COMMITTEES[p['official']]
    p['committee'] = {'filer_id': fid, 'kind': kind}

if __name__ == '__main__':
    json.dump(picks, open('picks.json', 'w'), indent=1, ensure_ascii=False)
    print(len(picks))
