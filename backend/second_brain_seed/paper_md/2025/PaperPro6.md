## The WannaCry Attack: How it Worked and What We  Learned

## [1]Devraj Singh,[2]Dhruv Parekh,[3]Narender Narwal

B.Tech student, Arya College of Engineering/AIET, Kukas, Rajasthan, India [1] B.Tech student, Arya College of Engineering/AIET, Kukas, Rajasthan, India [2] Assistant Professor, Dept of CSE, Arya College of Engineering/AIET, Kukas, Rajasthan, India

Devveditz@gmail.com Dhruvparekh13@gmail.com

Abstract -The WannaCry ransomware attack of May 2017 marked  a  pivotal  moment  in  the  history  of  cybersecurity, affecting over 200,000 systems across 150 countries. Exploiting a  vulnerability  in  Microsoft  Windows  via  the  Eternal  Blue exploit, the malware rapidly encrypted users' files, demanding Bitcoin  payments  for  decryption.  This  paper  explores  the technical  architecture  of  the  WannaCry  worm,  the  role  of leaked NSA tools, and the broader implications for cybersecurity preparedness. It also examines the response from global  institutions  and  highlights  lessons  learned  in  patch management, network security, and the socio-political consequences of state-sponsored cyber capabilities falling into public  hands.  The  study  emphasizes  the  need  for  continuous security updates, proactive defence strategies, and international cooperation to prevent similar future threats.

Keywords-Wannacry,Ransomware,Eternalblue,Cybersecurity

## I. INTRODUCTION

In May 2017, the world witnessed one of the most disruptive cyberattacks in history: the WannaCry ransomware outbreak. Within  hours,  the  malware  had  spread  across  the  globe, targeting unpatched Microsoft Windows systems and encrypting critical files while demanding ransom payments in Bitcoin. Hospitals in the UK, corporations in Europe and Asia, and infrastructure providers in multiple countries were affected. At the heart of the attack was Eternal Blue, a leaked exploit  originally  developed  by  the  U.S.  National  Security Agency (NSA), which took advantage of a vulnerability in the Server Message Block (SMBv1) protocol.

WannaCry was not just a technical incident - it was a wakeup call.  It  highlighted  the dangerous consequences of poor patch management, the risks posed by outdated systems, and the ethical dilemma of state-developed cyber weapons falling into the wrong hands. This paper provides a concise analysis of WannaCry's technical mechanisms, its real-world impact, and  the key  lessons  it taught the global  cybersecurity community. By examining this landmark event, the aim is to understand how such attacks can be prevented in the future through stronger policies, better system hygiene, and coordinated international responses.

## II. TECHNICAL BACKGROUND

WannaCry was a self-propagating ransomware worm that used a vulnerability in Microsoft Windows to spread without human interaction. The core exploit it used was Eternal Blue, a tool believed to be developed by the U.S.

[3]

Nnarwal6@gmail.com

<!-- image -->

National Security Agency (NSA) and later leaked by the hacker group Shadow Brokers. Eternal Blue exploited a

Fig1.Wana Flow Basic Cry

flaw  in  the  SMBv1  (Server  Message  Block  version  1) protocol, which allowed remote code execution on unpatched Windows systems. Once installed, WannaCry encrypted files using  AES  (Advanced  Encryption  Standard)  and  RSA encryption, making it nearly impossible for users to recover their data without the decryption key. Victims were shown a ransom  note  demanding  Bitcoin  payments,  with  threats  of permanent data loss if the ransom was not paid within a set timeframe.

A unique feature of WannaCry was its built-in kill switch. A cybersecurity  researcher  accidentally  discovered  that  the malware attempted to contact an unregistered domain before executing; registering that domain halted the attack's spread on many systems. However, variants without the kill switch emerged soon after.

WannaCry's  rapid  spread  was  largely  due  to  the  lack  of timely security updates. Microsoft had issued a patch (MS17010) in March 2017 - two months before the attack - but many organizations had not applied it, especially those using legacy systems like Windows XP.

## III. IMPACT AND RESPONSE

WannaCry had an immediate and devastating global impact, affecting more than 200,000 systems in over 150 countries Hospitals were  forced to cancel surgeries, trains  were delayed, and corporations suffered multi-million-dollar losses due to downtime and recovery efforts.

The ransomware's rapid spread  was  enabled  by unpatched systems, particularly in environments using outdated operating systems like Windows XP ,  which was no longer officially  supported  at  the  time.  Microsoft  responded  by issuing emergency security patches , including for unsupported  versions  of  Windows,  and  later  criticized  the hoarding of vulnerabilities by intelligence agencies.

Cybersecurity  firms  and  independent  researchers  played  a key role. Notably, a researcher going by the alias Malware Tech discovered a built-in kill switch domain , which-once registered-helped halt the malware's spread. Despite this, new variants without the kill switch soon emerged, though they were less widespread.

In the aftermath, international agencies including Europol , US-CERT , and Interpol collaborated on mitigation strategies. North Korea's Lazarus Group was later officially linked to the attack by the U.S. and other allies, framing the incident within the context of state-sponsored cyber warfare .

## IV. SECURITY LESSONS &amp; POLICY IMPLICATIONS

The  2017  WannaCry  ransomware  attack  exposed  critical flaws in cybersecurity, mainly through the exploitation of the Eternal Blue vulnerability in Windows systems. The attack spread rapidly across 150+ countries, impacting organizations  that  had  failed  to  update  their  systems,  even though Microsoft had released a patch months before. This highlighted a key security lesson: the importance of timely patch  management.  Regular  updates  are  essential  to  close vulnerabilities,  and  ignoring  them  can  lead  to  disastrous consequences, as seen with WannaCry.

Another  significant lesson is the role of cybersecurity awareness. While WannaCry spread automatically, it underscored  the  need  for  better  training  of  employees  on recognizing cyber threats and practicing safe digital habits. Cybersecurity awareness, alongside routine system updates, can significantly reduce the risk of such attacks.

The  attack also revealed the necessity of international cooperation in tackling global cyber threats. Law enforcement agencies and tech companies worked together across  borders  to  mitigate  the  damage.  This  cooperation demonstrated the power of sharing threat intelligence quickly, especially when facing cyberattacks of this scale.

On the policy front, WannaCry sparked debates on government  responsibility  regarding  cyber  vulnerabilities. Microsoft criticized the U.S. government for stockpiling the within days. Critical infrastructure and major organizations were  hit,  including  the UK's  National  Health  Service (NHS) , Renault , FedEx , Telefonica , and Deutsche Bahn .

Eternal  Blue  exploit  instead  of  disclosing  it,  which  could have prevented the attack. In response, some governments, including  the  U.S.,  introduced policy changes  like  the PATCH Act, which proposes clearer guidelines for handling discovered vulnerabilities. Additionally, WannaCry prompted governments to increase investments in cybersecurity  infrastructure,  underlining  the  importance  of securing both public and private sector networks

## CONLUSION

The  WannaCry  ransomware  outbreak  was  not  merely  a technical failure but a global wake-up call about the fragility of digital  systems  and  the  real-world  consequences  of neglected cybersecurity practices. It exposed how unpatched vulnerabilities,  outdated operating systems, and poor cyber hygiene  can combine  into  a perfect storm capable of paralyzing  critical  infrastructure  across  the  world.  From hospitals and transport networks to multinational corporations, the breadth of impact underscored the interconnected nature of modern systems and the cascading effects of cyber-attacks.

Importantly,  WannaCry  highlighted  the  urgent  need  for  a proactive,  rather  than  reactive,  approach  to  cybersecurity. The incident prompted many governments and organizations to  reconsider  their  policies,  emphasizing  regular  system updates, threat intelligence sharing, and coordinated incident response plans. It also ignited broader conversations around the ethics of stockpiling cyberweapons by state actors and the responsibility of software vendors to support legacy systems.

Ultimately,  WannaCry  stands  as  a  defining  moment  in cybersecurity history-one that has shaped defensive strategies  and  policymaking.  Learning  from  its  failures ensures that similar attacks can be mitigated or even prevented. As cyber threats continue to evolve, the lessons of WannaCry remain deeply relevant: vigilance, collaboration, and resilience are the cornerstones of digital security.

## REFERENCES

- Cimpanu ,  C.  (2017,  May  15). "WannaCry  ransomware attack  spreads  to  over  150  countries." Bleeping  Computer . Retrieved from:

https://www.bleepingcomputer.com/news/security/wannacry -ransomware-attack-spreads-to-over-150-countries/

- Symantec . (2017, May 15). "WannaCry: The Ransomware that Spread Across the Globe." Symantec Enterprise Blogs . Retrieved from:

https://www.symantec.com/connect/blogs/wannacryransomware-that-spread-across-globe

- Greenberg , A. (2017, May 15). "How the NSA's Hacking Tools  Escaped  Into  the  Wild." Wired .  Retrieved  from:

https://www.wired.com/2017/05/28/the-wannacryransomware-attack-has-global-security-implications/

- Microsoft . (2017, May 12). "Microsoft Security Response Centre: WannaCry Ransomware." Microsoft Security Blog . Retrieved from: https://blogs.microsoft.com/on-theissues/2017/05/12/microsoft-responds-wannacryransomware-attack/
- Europol . (2017, May 15). "Europol's role in the global fight against  ransomware." Europol  Official  Website .  Retrieved from: https://www.europol.europa.eu/activitiesservices/main-reports/europol%E2%80%99s-role-globalfight-against-ransomware
- Liu ,  H.,  &amp;  Wang,  L.  (2018). "Cybersecurity  policy response to the  WannaCry ransomware attack." Journal of Cybersecurity , 4(1), 45-55.
- United States Government Accountability Office (GAO).  (2018). "Cybersecurity:  Federal  agencies  should implement key controls to mitigate risk from WannaCry and similar threats." GAO Report . Retrieved from: https://www.gao.gov/assets/700/692479.pdf
- BBC News. (2017, May 15). "WannaCry: How the NHS was hit by cyberattack." BBC  News . Retrieved from: https://www.bbc.com/news/technology-39896555
- Kaspersky Lab. (2017, May 15). "WannaCry Ransomware: What  you  need  to  know." Kaspersky  Lab  Security  Blog . Retrieved from: https://www.kaspersky.com/blog/wannacryransomware/
- Hsu ,  L.  (2017,  May  15). "WannaCry  attack  shows vulnerabilities in global IT infrastructure." The  Verge . Retrieved from: https://www.theverge.com/2017/5/15/15642568/wannacryransomware-global-impact-nsa-leak
- "What  is  WannaCry CSO from:
- Fruhlinger ,  J.  (2017,  May  15). ransomware,  and  how  can  you  protect  yourself?" Online . Retrieved https://www.csoonline.com/article/3202999/what-iswannacry-ransomware-and-how-can-you-protectyourself.html
- The Guardian. (2017, May 15). "WannaCry cyber attack: NHS and companies across the world hit by ransomware." The Guardian . Retrieved from: https://www.theguardian.com/technology/2017/may/12/wan nacry-cyber-attack-nhs-and-companies-hit-by-ransomware
- Cohen ,  R.  (2017). "WannaCry: Lessons for the future of cybersecurity policy and law." Harvard Law Review , 130(8), 1897-1912.