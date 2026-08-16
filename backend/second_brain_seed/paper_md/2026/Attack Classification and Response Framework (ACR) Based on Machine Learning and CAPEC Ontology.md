Received 11 December 2025, accepted 29 December 2025, date of publication 12 January 2026, date of current version 23 January 2026.

Digital Object Identifier 10.1 109/ACCESS.2026.3653365

## Attack Classification and Response Framework (ACR) Based on Machine Learning and CAPEC Ontology

IVAN KAWAMINAMI , SICONG SHAO, SALIM HARIRI  AND CIHAN TUNC 

- NSF Center for Cloud and Autonomic Computing, The University of Arizona, Tucson, AZ 85719, USA

- School of Electrical Engineering and Computer Science, University of North Dakota, Grand Forks, ND 58202, USA

- Department of Computer Science and Engineering, University of North Texas, Denton, TX 76205, USA

Corresponding author: Sicong Shao (sicong.shao@und.edu)

This work was supported in part by the National Science Foundation (NSF) under Project NSF-2149969, Project NSF-1849113, Project (NSF) DUE-1303362 (Scholarship-for-Service), and Project (NSF) OIA-2218046; in part by the Army Research Laboratory under Grant W56KGU-20-C0002; in part by Consejo Nacional de Ciencia y Tecnología (CONACyT) for the Ph.D. Fellowship Program under Grant 786773; and in part by the University of North Dakota's Early Career Scholars Program Award.

### ABSTRACT 
The rapid evolution of cyber threats has created significant challenges for maintaining the security and resilience of enterprise systems. Existing approaches have relied heavily on manual analysis and rule-based mechanisms, resulting in delayed, inconsistent, and error-prone attack classification and response. To overcome these limitations, this study aimed to design and evaluate an automated Attack Classification and Response (ACR) framework capable of reducing manual intervention, improving classification accuracy, and providing timely and intelligent responses to cyberattacks. To achieve this objective, the proposed framework integrates three core components: 1) a novel Attack Footprint (AFP) data structure that that encodes real-time behavioral metrics, enabling ontology-driven response automation-an approach not previously explored in CAPEC/ATT&amp;CK-based systems; 2) an ensemble of machine learning models that has been trained to classify attacks accurately based on AFP features; and 3) a CAPEC-based ontology capable of define attack characteristics, relationships, and appropriate response actions for each attack type. The methodology combined supervised ML classification with ontology-driven reasoning to automate both the identification and mitigation of attacks in near real time. Experimental results demonstrated that the ACR framework achieved a 99.13% F1-score in attack classification and an average response latency of 4 seconds, significantly outperforming conventional manual or rule-based systems. Overall, the findings confirmed that the ACR framework effectively enhanced the accuracy, speed, and autonomy of cybersecurity operations while reducing human error and analysis time.

**INDEX TERMS** 
Cyberattack classification, cyberattack detection, ontology, CAPEC, automated detection and response, incident response, software security.

## I. INTRODUCTION

As the world increasingly shifted toward integrated digital infrastructures, the number and complexity of cyberattacks escalated exponentially. In this context, complexity refers not only to the volume of attacks but also to their evolving structure, behavior, and adaptability. Modern adversaries employ multi-stage, polymorphic, and context-aware strategies that combine legitimate and malicious actions across diverse environments. In particular, according to Palo Alto Networks [1], Security Operations Centers has been confronted with an overwhelming volume of approximately 36 billion security events daily, while over 90% of the response activities still relied on manual processes.

Consequently, this made it extremely challenging to manage and resolve threats effectively, resulting in an average resolution time of nearly six days per alert. Similarly, the FBI's 2023 Internet Crime Report [2] has revealed that cybercrime losses reached $12.5 billion in 2023 alone, with fraud causing $4.57 billion, business email compromise scams $2.9 billion, and tech support scams $1.3 billion in damages. In addition, the Anti-Phishing Working Group (APWG) has also reported 963,994 phishing incidents during the first quarter of 2024, with social media platforms being the primary targets [3]. Furthermore, as industries embraced the fourth industrial revolution, Supervisory Control and Data Acquisition (SCADA) systems-initially designed with limited security considerations-have become increasingly vulnerable to cyber threats due to their Internet connectivity [5]. Taken together, these growing and diverse threats underscore the urgent need for automated, intelligent mechanisms capable of handling massive alert volumes more efficiently than traditional manual methods.

Unlike existing CAPEC (Common Attack Pattern Enumerations and Classifications) or ATT&amp;CK-based knowledge systems that focus on static attack taxonomy or post-incident analysis, our ACR framework uniquely integrates live behavioral data with ontology reasoning. As a result, the system not only classifies but also autonomously executes countermeasures based on inferred relationships. However, despite these advancements, existing systems remain limited in handling today's evolving cyber threats. Rule-based or signature-driven systems cannot detect new or polymorphic attacks, while most ML-based IDSs suffer from high false-positive rates and rely on offline analysis without contextual reasoning. Moreover, existing frameworks rarely connect detection with actionable responses, resulting in delayed mitigation. This situation clearly demonstrates that there is a pressing need for an intelligent, real-time framework capable of integrating behavioral learning with semantic reasoning to automate both detection and response.

In response to this gap, researchers and security experts have proposed numerous methods to detect, classify, and mitigate cyberattacks. Initially, traditional rule-based systems and early data-analytics approaches were used to automatically identify and categorize detected threats [6]. Subsequently, with the advancement of artificial intelligence, several studies applied machine learning (ML) algorithms to classify attacks based on textual or behavioral data [8], [9]. However, these existing approaches exhibited several key limitations. First, many techniques remained manualintensive, requiring human analysts to verify alerts and determine appropriate responses [7]. Second, ML-based text classification methods often failed when different attacks shared similar text descriptions, reducing accuracy and reliability [8], [9]. Third, there has been a lack of standardized ontologies and information-sharing mechanisms for representing attack patterns and responses [10]. Fourth, existing frameworks lack comprehensive countermeasure descriptions that defined best practices for responding to different attack types [11]. Finally, most systems still relied on ad-hoc and reactive responses, making them unsuitable for real-time and large-scale cyber defense [12]. Collectively, these limitations highlighted the need for a unified and automated framework capable of integrating attack classification and response in a consistent and intelligent manner.

To address these challenges, this paper proposed the Ontology-Driven Attack Classification and Automated Response (ACR) Framework, which aimed to automate both the classification and response processes for cyberattacks. Specifically, the main objective has been to enhance the efficiency, accuracy, and speed of cyber defense operations by integrating machine learning and ontology-driven reasoning. The proposed framework employs a three-layer methodology:

1. Attack Footprint (AFP) Construction: A novel data structure has been developed to represent measurable system parameters (such as CPU usage, memory utilization, and I/O operations), providing a consistent and accurate depiction of attack behaviors.
2. Attack Classification: An ensemble of ML modelsincluding Random Forest, Support Vector Machine, and Gradient Boosting Decision Tree-has been trained using AFP features to identify attack types with high accuracy and robustness.
3. Automated Response: The CAPEC-based ontology has been integrated to store attack attributes and corresponding mitigation strategies, enabling automated reasoning to determine the most appropriate responses for each classified attack. The ontology extends CAPEC by linking attack patterns with behavioral indicators and response actions, enabling real-time automated reasoning.

Through this combined approach, the ACR framework provided near real-time classification and response with a 99.13% F1-score and an average latency of four seconds, significantly reducing manual workload and improving the overall resilience of cybersecurity systems.

The rest of the paper is organized as follows. Section II presents the related work of recent studies in this area. Next, Section III provides the preliminaries. Section IV presents our framework on how to classify and how to respond to each attack type automatically and in a timely manner. Then, Sections V and VI present the experimental results. In Sections VII and VIII, we discuss and summarize our research and provide future research directions.

## II. RELATED WORK

The related work is subdivided into attack classification and response techniques, CAPEC, and ontology-based attack classification. Specifically, Table 1 shows a comparison between related work and our research; the comparison focused on four parameters: ML classification, accuracy, incident response considerations, and real-world implementation. In particular, only papers with at least one of these parameters in related work were included. Overall, most analyzed papers used ML to classify cyberattacks, but half of these papers reached an accuracy of over 99%, which matches our experimental results. However, they did not account for data drift (when the input data distribution changes over time) and concept drift (when the relationship between the input variables and the target variable changes over time). To overcome these limitations, this problem was addressed by using incremental learning and implementing a two-step classifier. Additionally, most classification papers did not provide countermeasures or real-world implementation.

| Work Conducted | ML Classification | Accuracy (>99%) | Incident Response | Real World Implementation |
| :------------- | :---------------: | :-------------: | :---------------: | :-----------------------: |
| Riera [17]     |         ✅         |        ❌        |         ❌         |             ❌             |
| Tian [18]      |         ✅         |        ✅        |         ❌         |             ❌             |
| Yuan [19]      |         ✅         |        ❌        |         ❌         |             ✅             |
| Ismai [20]     |         ✅         |        ❌        |         ❌         |             ❌             |
| Raghunath [21] |         ✅         |        ✅        |         ❌         |             ❌             |
| Ahmadi [22]    |         ✅         |        ✅        |         ❌         |             ❌             |
| Ahakonye [23]  |         ✅         |        ✅        |         ❌         |             ❌             |
| Hughes [24]    |         ❌         |        ❌        |         ✅         |             ❌             |
| **This work**  |         ✅         |        ✅        |         ✅         |             ✅             |

TABLE 1. Comparison with related work.

## A. ATTACK CLASSIFICATION AND RESPONSE TECHNIQUES

For achieving prompt and effective cyber defense, accurate detection and classification of attack types have been critically important prerequisites. Therefore, this section presents a comprehensive overview of existing techniques for attack classification and the corresponding strategies for automated response.

Traditional intrusion detection systems (IDS), including signature, anomaly, and hybrid-based methods, remain limited in today's rapidly evolving cyber landscape. Signaturebased systems depend on predefined attack patterns, making them ineffective against zero-day exploits or polymorphic malware. Anomaly-based systems can detect deviations but often suffer from high false positive rates due to a lack of contextual understanding. Moreover, most IDS frameworks operate offline or require human analysis, preventing real-time mitigation. As cyber threats grow in scale and adaptability, AI-driven IDSs have emerged to automate feature extraction and classification; however, without semantic reasoning or contextual awareness, these systems cannot infer intent or prescribe suitable countermeasures. This gap motivates our ACR framework, which integrates adaptive ML classification with ontology-based reasoning to achieve real-time, context-aware detection and response [13].

For instance, C. Xenofontos [14] created an attack taxonomy using four layers of the Internet of Things (IoT) stack: device, infrastructure, communication, and service. The device layer encompasses physical devices and sensors that are vulnerable to tampering, side-channel attacks, and firmware manipulation. The infrastructure layer involves the hardware and software supporting the IoT system, which can be compromised due to poor configurations, unpatched software, and weak authentication. The communication layer relates to the protocols and networks connecting IoT devices, where weaknesses in encryption and insecure protocols can lead to man-in-the-middle attacks and data interception. The service layer covers application services, and user interfaces that may be compromised due to insecure APIs, inadequate user authentication, and poor session management.

Similarly, [15] presents a layered taxonomy of social engineering attacks, categorized by environment, approaches, and mediums, as well as a detailed taxonomy of countermeasures encompassing technical and non-technical solutions. The paper offers a structured framework for comprehending and mitigating social engineering threats, emphasizing the significance of awareness and training, technical controls, policies and procedures, and incident response. Additionally, in [16], the authors present a comprehensive systematic literature review on the use of machine learning methods for malware detection. It addresses the challenges related to performance accuracy, analysis type, and detection approaches. The study categorizes machine learning methods into different groups, evaluates recent algorithms, explores the obstacles and concerns in malware detection, and provides potential remedies, which can serve as a source of inspiration for future research. The taxonomy of machine learning methods for malware detection classifies algorithms based on the nature of learning and learning systems into unsupervised, supervised, semisupervised, and reinforcement learning.

ML algorithms have been utilized to classify attacks. For example, Riera et al. used a multi-label dataset for web attack classification based on CAPEC [17]. They used pre-trained binary ML models to classify web requests as non-malicious or malicious. In another study, Tian et al. studied the network-based DDoS attacks and classified them using federated learning to classify benign, UDP, TFTP, and MSSQL traffic based on the CICDDoS2019 dataset [18]; this dataset is an academic intrusion detection dataset that contains benign and commonly used DDoS attacks. Likewise, a study in [19] developed a hybrid spatiotemporal prediction framework that combines convolutional neural networks, an Informer, and a SoftMax classifier to improve the classification accuracy of network traffic.

Moreover, the study in [20] introduces a machine learning-based approach for predicting Distributed Denial of Service (DDoS) attacks. It focuses on classifying and predicting these attacks using Random Forest and XGBoost algorithms and utilizes the public dataset to develop a predictive framework. The study provides valuable insights into current attack trends and underscores the importance of using current datasets to comprehend DDoS attacks.

In a similar vein, in [21], the authors proposed an anomaly detection leverages advanced deep learning techniques, utilizing the XGBoost Regression Classifier to improve the identification and classification of cyberattacks such as Dis- tributed Denial of Service, phishing, cross-site scripting, and IoT attacks, which pose a threat to the cybersecurity of IoT devices, potentially leading to unauthorized access to private information or network control. Furthermore, researchers in [22] applied anomaly detection for industrial control systems using an ensemble of deep learning models for ICSs and their role in smart cities, focusing on cybersecurity threats and data utilization.

Additionally, authors in [23] discussed risk of intrusions and attacks in Industrial IoT systems, focusing on SCADA networks. It proposes combining efficient ML classifiers with feature selection techniques to enhance near real-time attack detection and classification in SCADA networks. The objective was to reduce computational complexity in vulnerability detection schemes, lower false alarm rates, and improve overall model execution time in SCADA systems.

Beyond detection and classification, automated response techniques are critically important to stop attacks and minimize their impacts in near real time. Hughes et al. [24] analyzed datasets to create an intrusion response system using signatures from CVE, NVD (National Vulnerability Database), ATT&amp;CK, MISP (Malware Information Sharing Platform), and CWE (Common Weakness Enumeration).

## B. CAPEC

The CAPEC is a catalog of attack patterns that provides a taxonomy designed to aid in developing secure software by organizing attack patterns within a broader software knowledge architecture [7]. Since its initial release, CAPEC has expanded through public contributions, serving as a repository for identifying, collecting, refining, and sharing attack patterns within the cybersecurity community.

According to previous research, Attack Patterns describe standard methods used to exploit software vulnerabilities. These patterns can then be used to detect them and mitigating their impact [6]. Consequently, they are generated through an in-depth analysis of real-world cyberattacks. For instance, Table 2 describes CAPEC attack-pattern 38 (''Leveraging / Manipulating Configuration File Search Paths''), illustrating features such as Attack Likelihood, Severity, Prerequisites, Skills Required, Consequences, and Mitigations. This example shows that the attributes provide insights into attacks and define appropriate responses to mitigate their impacts.

## C. ONTOLOGY-BASED ATTACK CLASSIFICATION

Ontologies formally represent and define categories, properties, and relationships between concepts for automation processes [25]. They serve as a controlled vocabulary, reducing complexity and confusion by organizing the jargon of a subject area. In this context, understanding and reference to concepts or categories become easier. The work in [6] describes the current situation and trends for sharing attack patterns that can significantly enhance cybersecurity by providing three key advantages: 1) Attack patterns that offer insights from the attacker's perspective, thus enabling defenders to anticipate threats accurately, 2) Generic patterns that reduce the risk of disclosing vulnerabilities specific to organizations, and 3) Attack patterns that minimize redundancy by providing a standardized format usable by multiple organizations. Nevertheless, there are two existing knowledge gaps: The need for a shared understanding of the concepts of attack patterns and the failure to recognize information sharing as a crucial usage of attack patterns. These gaps emphasize the importance of the need to create attack pattern-based ontologies for ensuring data quality, governance, discoverability, interoperability, accessibility, and reusability.


However, creating an ontology is more challenging than creating a taxonomy because it involves capturing the interrelationships between categories or concepts and encapsulating the language and terminology of the specific area being modeled. A well-designed ontology reveals how elements within the model are interconnected, allowing for inferences and support interoperability for those who participate in the system [26].

Furthermore, according to [6], the attack pattern ontology presents the complete attack process by capturing multiple vulnerabilities, attack methods, and consequences within a single attack pattern. It also provides a clear and comprehensive view of all classes and instances, allowing users to navigate and explore easily the entire ontology. The top-level classes of ontology produce a unified view of attack patterns, while the lower-level classes offer detailed examples and guidelines for filling in the content.

Unlike CAPEC, which only displays parent and child attack patterns at adjacent levels, the ontology's hierarchical structure offers a comprehensive overview of instance positions. In addition, the ontology's modular design allows the reuse of existing entities when adding new attack patterns, reducing redundancy. Users can easily relate new attack patterns to pre-existing entities, saving time, and improving efficiency in adding and editing information.

Finally, Entities in the ontology can be defined using axioms or logical expressions, and this can simplify the process to edit or expand the ontology using finite-state machines. It enables users to perform various query actions and operations, such as filtering data, checking data existence, extracting data, and constructing figures.

While prior works have integrated CAPEC or ATT&amp;CK with ML for attack characterization, none to our knowledge combine runtime behavioral modeling AFP, incremental learning, and ontology-driven response automation in a unified framework.

## III. PRELIMINARIES

This section provides the foundational concepts and definitions necessary to understand the proposed Attack Classification and Response (ACR) framework.

## A. PROBLEM STATEMENT

Current techniques for classifying and responding to cyberattacks are slow, reactive, manual, error-prone, and over- whelmed by a massive influx of alerts [1], [7]. They often rely on text-based descriptions that are problematic when multiple distinct attacks share similar textual description or when the same type of attack is described differently [8], [9].

| CAPEC Feature          | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| :--------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Name**               | Leveraging/Manipulating Configuration File Search Paths                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| **ID**                 | 38                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Description**        | This pattern of attack involves an adversary loading a malicious resource into a program's standard path so that when a known command is executed then the system instead executes the malicious component.The adversary can either modify the search path a program uses, like a PATH variable or classpath, or they can manipulate resources on the path to point to their malicious components. J2EE applications and other component-based applications that are built from multiple binaries can have very long list of dependencies to execute. If one of these libraries and/or references is controllable by the attacker, then application controls can be circumvented by the attacker.                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| **Attack Likelihood**  | High                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| **Typical Severity**   | Very High                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **Prerequisites**      | The attacker must be able to write to redirect search paths on the victim host.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| **Skills Required**    | To identify and execute against an over-privileged system interface. Level: Low                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| **Consequences**       | Confidentiality, Integrity, Availability, Access Control, Authorization                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| **Mitigations**        | - Design: Enforce principle of least privilege<br>- Design: Ensure that the program's compound parts, including all system dependencies, classpath, path, and so on, are secured to the same or higher-level assurance as the program<br>- Implementation: Host integrity monitoring                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| **Example Instances**  | Another method is to redirect commands by aliasing one legitimate command to another to create unexpected results. the Unix command "rm" could be aliased to "mv" and move all files the victim thinks they are deleting to a directory the attacker controls.<br><br>In a Unix shell.profile setting:<br>&nbsp;&nbsp;&nbsp;&nbsp;`alias rm=mv /usr/home/attacker`<br>In this case the attacker retains a copy of all the files the victim attempts to remove.<br><br>A standard UNIX path looks similar to this:<br>&nbsp;&nbsp;&nbsp;&nbsp;`/bin:/sbin:usr/bin:/usr/local/bin:/usr/sbin`<br>If the attacker modifies the path variable to point to a locale that includes malicious resources then the user unwittingly can execute commands on the attackers' behalf:<br>&nbsp;&nbsp;&nbsp;&nbsp;`/evildir/bin:/sbin:usr/bin:/usr/local/bin:/usr/sbin`<br>This is a form of usurping control of the program and the attack can be done on the classpath, database resources, or any other resources built from compound parts. At runtime detection and blocking of this attack is nearly impossible, because the configuration allows execution. |
| **Related Weaknesses** | - CWE-426 Untrusted Search Path<br>- CWE-427 Uncontrolled Search Path Element                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **Taxonomy Mappings**  | - 1574.007 Hijack Execution Flow: Path Interception by PATH Environment Variable<br>- 1574.09 Hijack Execution Flow: Path Interception by Unquoted Path                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |


There is also no standardized ontology for sharing attack pattern information, and existing methods lack clear guidelines for selecting the most effective responses for each attack type [10], [11]. These limitations emphasize the urgent need for an approach that integrates automated, and accurate attack classification and response using a structured ontology. The ontology will be used to recommend and execute appropriate countermeasures, enhancing efficiency, and consistency in cyber defense. The ACR framework is primarily developed to overcome these limitations.

The framework introduces the AFP data structure that accurately characterize the attack behaviors at run time. The AFP parameters are obtained using monitoring tools, which enable precise classification based on ML ensemble. The ACR framework integrates a CAPEC-based ontology to determine for each detected attack type, its attributes, countermeasures and the appropriate responses to mitigate the attack impacts or stop its propagation. Consequently, the ACR framework significantly enhances cyber-attack defense by automating detection and response processes and thus reducing manual efforts to respond to sophisticated attacks.

Figure 1 illustrates the development approach of the ACR framework. The main ACR activities can be divided into three phases: 1) Learning Phase that is used to identify the ML model to be used to classify each attack type based on the proposed AFP data structure; 2) Execution Phase that is used to classify attack type using the ML-based Attack Classification (ML-AC) model developed during the learning phase; and 3) Response Selection phase that utilizes an ontology derived from the MITRE CAPEC to identify for each

attack type all its attributes including attack targets, methods used to launch the attack, vulnerability exploited, counter methods, consequences of successful attack, just to name a few. The counter methods define the appropriate responses to each attack type.

```mermaid
    flowchart LR
    %% Fasa 1: Learning Phase
    subgraph LP [Learning Phase]
        Dataset[(Attack Training Dataset)] -- "data" --> Generator[Attack Footprint Generator]
        Generator -- "AFP" --> FS1[Feature Selection]
        FS1 -- "AFP" --> AM[Attack Model]
    end

    %% Fasa 2: Execution Phase
    subgraph EP [Execution Phase]
        PLR[Physical and Logical Resources] -- "data" --> ADT[Attack Detection Tools]
        PLR -- "data" --> MT[Monitoring Tools]
        
        ADT -- "alert" --> AFE[Attack Footprint Extractor]
        MT -- "data" --> AFE
        
        AFE -- "AFP" --> FS2[Feature Selection]
        FS2 -- "AFP" --> MAC[ML-based Attack Classification]
    end

    %% Fasa 3: Response Selection
    subgraph RS [Response Selection]
        CAPEC[(CAPEC)] -- "Attack data characteristics" --> AAO[Attack Attributes Ontology]
        AAO -- "Attack attributes" --> ARS[Attack Response Selection]
    end

    %% Hubungan Antara Fasa
    AM -- "ML model" --> MAC
    MAC -- "AFP prediction" --> ARS
    ARS --> PLR

```
    
FIGURE 1. ACR Framework and its main modules.


## B. LEARNING PHASE

The learning phase, in Figure 1, consists of four parts: attack training dataset, AFP generator, feature selection, and attack classification model. Next, we describe each real-life attack scenarios used to train the ML models.

## 1) ATTACK SCENARIOS DESCRIPTION

In this subsection, some frequently launched attack scenarios from the Atomic Red Team library [27] are presented. This library provides attack scripts mapped to the MITRE ATT&amp;CK framework [28]. The selected scripts were executed to assess the classification capability and overall effectiveness of the proposed ACR framework. The corresponding attack scenarios are listed as follows:

1. Abuse-msiexec: msiexec.exe is a command-line utility for Windows installer, which can be exploited by attackers to execute local or network accessible Microsoft Software Installer (MSI) files or even dynamic link libraries (DLLs). This allows attackers to execute the script as a trusted entity and even elevate its system privileges. MITRE explains that AppleJeus cryptocurrency malware is one example that used MSI installer [29].
2. Abuse-regsvr: Regsvr32.exe is a command-line program to register/unregister object linking, embedding controls, and DLLs. Malicious use may avoid triggering security tools because the regsvr32.exe process is recognized as a legitimate Windows process. For example, AppleSeed backdoor used this vulnerability for its installation [30].
3. Abuse-rundll32: Similarly, threat actors use rundll32.exe to proxy the execution of a malicious code. rundll32.exe does not trigger alerts by security tools because its operations are considered normal Windows operations. However, rundll32.exe can execute DLL payloads, control panel item files, and scripts such as JavaScript.
4. Application-window-discovery: Upon successful execution of a malicious code, adversaries try to get a list of running applications. This list could have information about the system's use or provide the system context.
5. Automated-exfiltration: Adversaries attempt to retrieve sensitive data by leveraging system's commands remotely. For example, RedCurl (a threat actor for corporate espionage) used batch scripts to collect information about local accounts, emails, domain information, etc. [31].
6. Exfiltration-HTTP: Threat actors seek to steal data using exfiltrating techniques over an alternative unencrypted protocol such as HTTP. This is especially a concern as some platforms allow direct download of files via a web console using unencrypted protocols.
7. Invoke-HTML-app: Attackers use the execution file mshta.exe, a Windows native binary software able to proxy execution of malicious HTA (HTML Application) files. These HTA files are the source code for HTML applications, usually programmed in a JavaScript or VBScript through a trusted utility. The mshta.exe can be used to bypass application control tools or browser security settings.
8. Invoke-app-path-bypass: PowerShell is used to launch malicious code at the start of a process, download and run executables from the Internet, etc.
9. Malicious-copy: Adversaries use tools from an external system to copy information from the compromised environment using network or alternate protocols. Copy tools are commonly used, but this attack involves copying a large number of files in a systematic and automated manner, and that behavior can used to trigger detection.
10. Process-injection: Threat actors inject malicious code into known processes via the asynchronous procedure call queue to evade process-based defenses. This allows the attacker to execute an arbitrary malicious code by attaching it to the execution of a normal process.
11. Ransomware: Adversaries encrypt system data and files, preventing users from accessing those files if they do not pay the requested ransom amount. A large number of ransomware attacks have been seen in recent years, such as WannaCry, CryptoLocker, Petya, etc. causing more than a billion USD financial losses in 2023 [32].
12. Mavinject: Attackers may abuse the Microsoft Application Virtualization Injector executable file (mavinject.exe) to proxy the execution of malicious code. This attack can be considered a process injection attack.
13. Shellcode-VBA: Threat actors download a malicious script code into the target system, which once executed generates a file that will inject malicious code into the system. Adversaries may inject malicious code into processes to obtain an elevated privilege status allowing them to launch attacks while avoiding detection by current defense tools.
14. Network-discovery: using tools such as trusted system commands, attacker can obtain information about remote hosts and local network devices connected to the attack target.
15. Service-installation: Attackers install a malicious service or modify an existing service. The service can be executed at startup such that it can persist after shutdown.
16. Cookies-stealing: Adversaries steal web applications or service session cookies, but attackers need access to specific common system locations. Adversaries steal web application or service session cookies to obtain authenticated access to specific common system locations.

## 2) ATTACK FOOTPRINT (AFP)

The AFP data structure is designed to assist in identifying and classifying cyberattacks. AFP provides deeper insights into attack behaviors by continuously monitoring detailed host computer metrics, enabling attack classification and response on the fly. The AFP data measured at run time accurately captures the unique characteristics of various cyberattacks by performing data preprocessing on raw data measurements. The AFP data represents various monitored processes and how their resources are consumed during the cyberattack (e.g., CPU usage, memory utilization, I/O operations). Then, the AFP is used to form feature representation for the ML ensemble model to classify cyberattacks. This AFP data helps in understanding the attack's behavior and facilitates the identification of attack types. By leveraging real-time security monitoring tools, dimensionality reduction techniques (i.e., LS [33]), and a machine learning ensemble model, the AFP enables accurate classification to cyber-attacks in near real-time [34], [35].

A security monitoring tool was developed to collect raw data measurements based on the monitored host computer [34], [35]. For each monitored process listed in Table 3, raw data were gathered related to process memory and CPU utilization, threads and handlers associated with the monitored process, process I/O operations, and other relevant parameters. CPU-related raw data measurements serve as critical indicators of attack behaviors, particularly in scenarios like DoS/DDoS attacks, where malicious activities significantly elevate CPU utilization. Memory-related raw data measurements provide strong evidence of suspicious memory exploitation, including executing malicious shellcode designed to exploit memory vulnerabilities or inject unauthorized code into running processes. Additionally, I/O-related and connection information-related (i.e., TCP connection) raw data measurements reveal abnormal disks or network access patterns, such as unexpected data exfiltration or unauthorized file system modifications, further enhancing the ability to identify and classify cyberattacks effectively.

Table 4 provides a comprehensive overview of various performance and resource utilization raw data measurements for each process running on the Windows operating system, collected from Windows Management Instrumentation (WMI) [35]. Metrics such as PercentCpuUsage and PercentProcessorTime capture CPU consumption, while rss, vms, and PrivatePageCount track memory usage. Disk and network activities are represented through metrics including ReadTransferCount, WriteTransferCount, TcpBytesSent, and TcpBytesReceived. Kernel-level resource allocation insights are available from fields like QuotaPagedPoolUsage and PoolNonpagedBytes. These detailed measurements are critical for performance monitoring, debugging, and optimizing Windows-based systems. Various critical processes are monitored, shown in Table 3, and for each process, its measurement information is shown in Table 4.

### Monitored process names

|                            |                             |                               |
| :------------------------- | :-------------------------- | :---------------------------- |
| `ApplicationFrameHost.exe` | `NVDisplay.Container.exe`   | `sihost.exe`                  |
| `ctfmon.exe`               | `OfficeClickToRun.exe`      | `SgrmBroker.exe`              |
| `cmd.exe`                  | `powershell.exe`            | `smss.exe`                    |
| `conhost.exe`              | `python.exe`                | `spoolsv.exe`                 |
| `csrss.exe`                | `RegAsm.exe`                | `StartMenuExperienceHost.exe` |
| `dllhost.exe`              | `Regsvr32.exe`              | `svchost.exe`                 |
| `dwm.exe`                  | `Registry`                  | `taskhost.exe`                |
| `explorer.exe`             | `regsvcs.exe`               | `taskhostw.exe`               |
| `fontdrvhost.exe`          | `rundll32.exe`              | `werfault.exe`                |
| `LMS.exe`                  | `RuntimeBroker.exe`         | `WinStore.App.exe`            |
| `lsass.exe`                | `SecurityHealthService.exe` | `wininit.exe`                 |
| `mavinject.exe`            | `SecurityHealthSystray.exe` | `winlogon.exe`                |
| `Memory Compression`       | `services.exe`              | `WmiPrvSE.exe`                |
| `mshta.exe`                | `ShellExperienceHost.exe`   |                               |

TABLE 3. Monitored processes before preprocessing.

To ensure optimal representation, the AFP includes a data preprocessing phase that refines collected raw data measurement.

The data preprocessing aims to enhance data quality, mitigate inconsistencies, and improve classification accuracy and response. The following methods were used for data processing: (1) Categorical variables were transformed into numerical values using label encoding techniques [36]. This conversion enables machine learning models to interpret categorical data effectively. (2) Missing values in numerical features were imputed using the column-wise mean value that can preserve the overall distribution of data and prevent loss of information due to missing values, ensuring that missing data points are filled with a representative value rather than arbitrary placeholders. (3) The raw data are processed using a sampling window of 1 second, where the mean value of each raw the measurement within this window is computed, ensuring method smooths out instantaneous fluctuations and provides a reliable representation of the underlying data trends. (4) To normalize feature values across different scales, min-max

Normalization [37] was applied, preventing features with larger magnitudes from dominating those with smaller magnitudes, thus ensuring stable training of ML models. After the AFP is created, each AFP feature explicitly identifies the process name and its associated measurement, as shown in APPENDIX A. For instance, powershell.exe\_write\_count describes the number of write operations performed by PowerShell. Another example, ruby.exe\_pagefile, captures the current virtual memory page file size used by Ruby. Such features enable clear mapping between processes and resource measurements under attack scenarios and highlight correlations indicative of specific attacks. For example, in an ''abuse msiexec'' attack scenario, attackers exploit a legitimate system file, and this malicious behavior manifests clearly in the msiexec.exe\_connections\_info feature.The AFP provides significant advantages in analyzing attack behaviors, enabling efficient identification and classification of cyber threats. By capturing granular, real-time host computer metrics, the AFP supports precise behavioral analysis, revealing irregular resource consumption patterns characteristic of malicious activities.


| **Measurement**           | **Measurement Description**                                                                                                                                               |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `PercentCpuUsage`         | Represents the percentage of CPU cycles being utilized by the process.                                                                                                    |
| `TcpBytesSent`            | Total bytes transmitted over TCP connections by the process.                                                                                                              |
| `TcpBytesReceived`        | Total bytes received over TCP connections by the process.                                                                                                                 |
| `num_handles`             | The number of operating system handles opened by the process. Handles represent access to resources.                                                                      |
| `ThreadCount`             | Active threads running in the process. Each thread represents a unit of execution within the process.                                                                     |
| `system`                  | The CPU time in seconds spent by the process in kernel mode, where the operating system executes low-level system functions on behalf of the process.                     |
| `user`                    | The amount of CPU time in seconds spent executing user code by the process.                                                                                               |
| `other_count`             | The number of I/O operations classified as "other" performed by the process, neither read nor write.                                                                      |
| `OtherTransferCount`      | The total volume of data in bytes transferred during "other" I/O operations by the process.                                                                               |
| `num_page_faults`         | The number of page faults triggered by the process. A page fault occurs when the process accesses memory that is not currently mapped to physical RAM.                    |
| `PageFileUsage`           | Bytes of the page file (virtual memory) being used by the process. Page files are used to extend the process's memory beyond physical RAM.                                |
| `lpeak_pagefile`          | Maximum bytes of the page file used by the process at any point.                                                                                                          |
| `PeakVirtualSize`         | Maximum virtual memory in bytes allocated by the process during its lifetime.                                                                                             |
| `peak_wset`               | Maximum size in bytes of the working set, or the physical memory actively used by the process.                                                                            |
| `ionice`                  | The I/O priority level of the process, which determines how much access it gets to storage resources.                                                                     |
| `PrivatePageCount`        | The total amount of memory in bytes allocated privately to the process.                                                                                                   |
| `QuotaNonPagedPoolUsage`  | The current size in bytes of non-paged pool memory being used by the process. Non-paged pool memory stays in physical RAM and is used for kernel-mode operations.         |
| `QuotaPagedPoolUsage`     | The current size in bytes of paged pool memory used by the process. Paged pool memory can be swapped to the page file when not actively in use, which helps conserve RAM. |
| `peak_nonpaged_pool`      | The maximum amount bytes of non-paged pool memory ever used by the process.                                                                                               |
| `ReadOperationCount`      | The total number of read operations performed by the process.                                                                                                             |
| `ReadTransferCount`       | The total number of bytes read by the process during disk or network operations.                                                                                          |
| `vms`                     | The total virtual memory in bytes allocated to the process.                                                                                                               |
| `rss`                     | The Resident Set Size, which represents the amount of physical RAM in bytes currently allocated to the process.                                                           |
| `WriteOperationCount`     | The total number of write operations performed by the process.                                                                                                            |
| `WriteTransferCount`      | The total volume of data in bytes written during disk or network operations.                                                                                              |
| `IODataOperationsPerSec`  | The rate of I/O read and write operations per second performed by the process.                                                                                            |
| `IOOtherOperationsPerSec` | The rate of "other" I/O operations per second performed by the process.                                                                                                   |
| `read_bytes`              | The cumulative number of bytes read from storage by the process.                                                                                                          |
| `read_count`              | The total number of read operations performed by the process, which may include disk reads and network fetches.                                                           |
| `write_bytes`             | The cumulative number of bytes written to storage by the process.                                                                                                         |
| `write_count`             | The total number of write operations performed by the process.                                                                                                            |
| `IODataBytesPerSec`       | The rate of bytes read and written per second by the process.                                                                                                             |
| `IOOtherBytesPerSec`      | The rate of "other" I/O data transfers in bytes per second performed by the process.                                                                                      |
| `PageFaultsPerSec`        | The rate at which the process generates page faults per second.                                                                                                           |
| `pagefile`                | The current size of the page file used by the process for virtual memory.                                                                                                 |
| `PageFileBytesPeak`       | The maximum size of the page file used by the process during its lifetime.                                                                                                |
| `PercentPrivilegedTime`   | The percentage of processor time spent by the process in privileged kernel mode.                                                                                          |
| `PercentProcessorTime`    | Processor time average consumed by the process, combining both user mode and kernel mode operations.                                                                      |
| `PercentUserTime`         | The percentage of processor time spent executing user-mode instructions by the process.                                                                                   |
| `PoolNonpagedBytes`       | The total amount of non-paged pool memory in bytes used by the process.                                                                                                   |
| `paged_pool`              | The total amount of paged pool memory in bytes used by the process.                                                                                                       |

TABLE 4. Monitored raw data mesurements for each process from window management instrumentation (WMI) [34].

### Feature Values Comparison

| Features                               | abuse_msiexec (Red) | normal (Blue) |
| :------------------------------------- | :-----------------: | :-----------: |
| `ctfmon.exe_rss`                       |        0.60         |     0.22      |
| `spoolsv.exe_peak_wset`                |        0.50         |     0.20      |
| `SecurityHealthService.exe_read_bytes` |        0.05         |     0.48      |
| `sihost.exe_paged_pool`                |        0.62         |     0.28      |
| `sihost.exe_peak_wset`                 |        0.55         |     0.44      |
FIGURE 2. Top 5 features comparison between normal and abuse-msiexec AFP.

The feature representations derived from AFP data empower ML models to classify attacks accurately. The correlation between diverse AFP features and attacks is instrumental in detecting subtle and sophisticated attacks. Hence, the AFP serves as an effective approach for attack classification.

Moreover, the dimensionality reduction techniques can optimize AFP feature sets, significantly enhancing computational efficiency without losing critical information. After concatenating the feature vectors obtained from the monitored processes, the initial AFP dataset resides in a high-dimensional feature space, posing challenges for efficient analysis and classification. (i.e., more than 1,000). This high dimensionality can be caused by having many unnecessary features, and consequently, the number of irrelevant features can be significantly reduced. These irrelevant features can make the attack classification procedure take excessive time to complete. In our ACR framework, feature selection is applied to identify the most relevant features that will be used to optimize the AFP data.

After feature selection, 152 AFP features were retained, as shown in APPENDIX A. The feature selection procedure is described as follows. First, numerical features were selected to reduce the data dimensionality and then remove the constant features. This reduces storage and speeds up the dataset's operations. Second, correlation analysis was performed to remove the features which are perfectly correlated to other features (the change in the value of one feature is exactly proportional to the change in the value of the other feature). This avoids redundancy and increases computational efficiency because features that do not provide relevant information is removed. Third, Laplacian Score (LS) [33] ws applied, which is an unsupervised feature selection (FS) method that can further select features that best preserve the data manifold structure. Note that LS is an unsupervised learning algorithm that only needs normal data to perform feature selection, and this was the main reason this particular approach was selected.

Assume a dataset $X = \{x_1, x_2, \dots, x_m\} \in \mathbb{R}^{n \times m}$ , where $n$ is the number of features and $m$ is the number of samples. Therefore, $f_r^T = [f_{r1}, f_{r2}, \dots, f_{rm}] \in \mathbb{R}^m$ is the $m$-dimensional vector representing the $r^{th}$ feature in the dataset. Also, $x_j = [x_{1j}, x_{2j}, \dots, x_{nj}]^T \in \mathbb{R}^n$ is the n-dimensional vector representing $j^{th}$ sample in the dataset. In LS, features are selected based on their ability to preserve locality, as shown in Eq. (1). Specifically, in manifold learning, the locality structure is represented by $k$ nearest neighbors, and many different weight matrices can measure the similarity. In this work, cosine similarity is defined as in Eq. (3) where $N_k ( x_i )$ denotes the set of $k$ nearest neighbors of the sample $x_i$ , $D$ is the diagonal matrix, and $D_ii$ is the column/row sum of $W_{ij}$ (because $W$ is a symmetric matrix that captures how close two sample $x_i$ and $x_j$ are to each other). Variance in data manifolds can be assessed by Eq. (2) using spectral graph theory [34]. The weighted mean of the $r^{th}$ feature can be removed by Eq. (4). Let $L = D -W , L$ is called Laplacian matrix. After a few simple algebraic steps, Eq. (1) is compactly reformulated as Eq. (5):

$$L_r = \frac{\sum_{ij} (f_{ri} - f_{rj})^2 W_{ij}}{\text{Var}(\text{f}_r)}, \tag{1}$$

$$\text{Var}(\text{f}_r) = \sum_i (f_{ri} - \mu_r)^2 D_{ii}, \tag{2}$$

$$W_{ij} = \begin{cases} \frac{|x_i^T x_j|}{\|x_i\| \|x_j\|}, & \text{if } x_j \in \text{N}_k (x_i) \text{ or } x_i \in \text{N}_k (x_j), \\ 0, & \text{otherwise}, \end{cases} \tag{3}$$

$$\tilde{f}_r = f_r - \frac{f_r^T D 1}{1^T D 1} 1, \tag{4}$$

$$L_r = \frac{\tilde{f}_r^T L \tilde{f}_r}{\tilde{f}_r^T D \tilde{f}_r}. \tag{5}$$

Laplacian scores are smaller when a feature contributes more to a locality's perverse criteria. There are two aspects to the minimization problem: a feature's locality preserve capability is determined by the numerator in (1), i.e., if two samples $x_i , x_j$ resemble each other, i.e., $w_{ij}$ is relatively larger, then $∣  f_{ri} - f_{rj} ∣$ should be smaller, and vice versa; the denominator in Eq. (1) indicates the feature's representative capability; a larger variance indicates a better feature. The task of selecting the m most relevant features is solved by greedily selecting the top m ranked features with the smallest LS values.

APPENDIX B presents the distribution of the features for abuse-msiexec AFP in a boxplot. Features without change were omitted, and values were normalized for consistency.

During an abuse-msiexec attack, the features' values align with their respective distribution, and specific feature distributions can be added to describe the attack pattern. By meticulously analyzing the AFP features, crucial insights can be gained into the behavior and utilization of system resources during attacks. This understanding is instrumental in empowering us to mitigate the impact of such attacks.

Figure 2 compares five features with the most fluctuation between normal behavior and abuse-msiexec AFP. It contains four processes, such as ctfmon.exe, which stands for ''Collaborative Translation Framework Monitor.'' It is a process part of Microsoft Office and Windows for speech recognition, handwriting recognition, and translation. spoolsv.exe is a system process that manages printing and faxing tasks. SecurityHealthService.exe is a service responsible for monitoring and reporting the system health and security status. sihost.exe is a critical system process in Windows that handles several graphical elements in Windows, such as the Start menu, taskbar transparency, and other shell-related services essential for the smooth operation of the Windows user interface. It also contains four features, Resident Set Size (RSS), that monitor physical memory usage by processes. The peak set indicates the maximum memory usage of a process. Read Bytes tracks the I/O read operations performed by a process. Paged Pool monitors the amount of system memory used by kernel-mode components that can be paged to disk.

Figure 2 shows SecurityHealthService.exe performs higher activity under normal conditions than an abuse msiexec attack, however, the features ctfmon.exe\_rss, sihost.exe\_paged\_pool, sihost.exe\_peak\_wset, and spoolsv.exe\_peak\_wset show higher activity under the abuse attack. Under normal conditions, SecurityHealthService.exe is responsible for monitoring and reporting the health and security status of the system, performing regular scans, health checks, and updates, resulting in significant disk I/O and memory usage. However, during an abuse msiexec attack, the malware uses a trusted system file to hinder the normal functioning of SecurityHealthService.exe to evade detection, leading to lower activity. Simultaneously, the attack increases the resource usage of other processes. The attack leads to increased sihost.exe\_paged\_pool and sihost.exe\_peak\_wset usage as the Shell Infrastructure Host, creating new windows and visual elements, increasing memory usage. Those are expected situations. However, ctfmon.exe\_rss and spoolsv.exe\_peak\_wset increased memory usage indicates manipulation into text input services and the print spooler service, respectively, for malicious purposes. This pattern indicates attempts to evade security mechanisms and exploit system processes to achieve its goals.

## 3) ATTACK CLASSIFICATION MODELS

In the learning phase, ML algorithms were applied to the attack training dataset to learn the attack behaviors to be classified. In the prediction phase, a test attack instance is classified as a specific type of attack. The ML algorithms used for cyberattack classification models are presented below.

Random Forest (RF): The RF algorithm [38] is an ensemble model that combines many decision trees on various sub-samples of the dataset and uses averaging to enhance classification performance and reduce over-fitting. In addition, when splitting nodes during decision tree construction, the best split is determined using a random subset of the total features.

These two types of randomness decrease the forest model's variance due to increasing individual decision trees' variance. RF is composed of t decision trees. The trees of RF calculated observations represented by d-dimensional feature space $x ∈ R^d$ . The training samples $X^n$ , upon arrival at the node are divided into partitions by a splitting function $f^n$ into two subsets $X^{n}_{f n = 1}$ and $X^{n}_{f n =-1}$. A randomly selected set of $F^n$ for training RF is created, and the best $f^n$ is selected according to the impurity measure, such as information gain and Gini impurity. $P^{t}_l ( m )$ (i.e., class distribution) of each leaf node $l$ of a tree $t$ is saved. The feature space of the sample is passed through every tree t until it arrives at leaf node $l ( x )$ . The class probability distributions from all trees are averaged. The final prediction of class distribution is given by :

$m^* (x) = arg \max_m \frac{1}{T} \sum_t P^t_{l(x)} (m).$

A tree generates prediction by computing the distribution of each class of the training samples by the leaf where a training sample falls; afterward, the ensemble model averages the class distribution of all the decision trees.

Support Vector Machine (SVM): SVMs [39] are classification models that create hyperplanes that efficiently separate data into different categories with the largest margin between the categories. To estimate margins, SVM uses different kernel functions (i.e., linear kernel, radial basis function (RBF) kernel, polynomial kernel, and sigmoid kernel) to maximize the margins between hyperplanes. SVMs classify the categories of data by selecting a set of support vectors, which are elements of the training dataset that defines the optimal hyperplanes in the feature space.

SVM maximizes the margin between classes in given a dataset of $\{ ( x_i , y_i ) , i ∈ \{ 1 , . . . , n \} , x_i ∈ R^d , y_i ∈ \{+ 1 , -1 \} \}$ , where $x_i$ represents the feature space and $y_i$ is the label of given samples. The label of sample $x$ , is determined by $\hat{y} = sign ( w^T ∅ ( x ) + b )$ , where $∅ ( x )$ is the kernel function and $w$ is the vector that needs to learn. By computing the optimization task, the optimal hyperplane is learned as follows :

$$\begin{aligned}
& minimize \, \frac{1}{2} (w^T \cdot w) + C \sum_{i=1}^n \xi_i, \\
& s.t. \, y_i (w^T \cdot \phi(x_i) + b) \ge 1 - \xi_i, \\
& \xi_i \ge 0, \quad i = 1, \dots, n,
\end{aligned} \tag{7}$$

where $C$ is a regularization term and $ξ$ is a slack parameter. Its dual form is computed by :

$$\begin{aligned}
& \sum_{i=1}^n \alpha_i - \frac{1}{2} \sum_{i=1}^n \sum_{j=1}^n \alpha_i \alpha_j y_i y_j K(x_i, x_j), \\
& s.t. \, \sum_{i=1}^n \alpha_i y_i = 0, \quad 0 \le \alpha_i \le C, \quad i = 1, \dots, n,
\end{aligned} \tag{8}$$

where kernel function is represented by $K ( x_i , x_j )$ . The prediction is given by :

$$\hat{y} = sign \left( \sum_{i=1}^n \alpha_i y_i K (x_i, x) + b \right). \tag{9}$$

This optimization can be calculated by a sequential minimal optimization decomposition approach [39]. This binary classification-based SVM can be transformed into multi-class classification SVM by combining several two-class SVMs in a special format through the one-against-one method, thus forming a multi-class SVM. The one-against-onebased SVM for multi-class prediction requires $M ( M -1 ) / 2$ two-class classifier for performing M-class classification. Each two-class SVM is learned using data from two corresponding classes. A voting scheme is leveraged for testing after all the two-class SVMs are trained. Therefore, the unknown observation is classified as the attack class, given the largest voting.

Gradient Boosting Decision Tree (GBDT): GBDT-based ensemble methods construct a tree base learner sequentially by calculating the gradients of the residuals of the previously built tree base learners. Given T , trees for the ensemble model, the prediction function is shown as :

$$y(\hat{x})^T = \sum_{i=1}^T f_i(x), \tag{10}$$

where $f_i$ is the prediction from the $i^{th}$ tree base learner. The $( T + 1 ) -th$ trees are constructed by minimizing a regularized objective function.

$$L = \sum_{i=1}^n l \left( y_i, \hat{y}_i^T + f_{T+1} (x_i) \right) + \Theta (f_{T+1}), \tag{11}$$

where $l ( y_i , \hat{y}_{i}^T + f_{T + 1} ( xi ) )$ is determined by the initial (and possibly subsequent) moments of the loss function of a powerful learner $l ( y_i ,\hat{y}_{i}^{T} )$ , and the regularization function 2 penalizes the complexity of the $( T + 1 ) -th$ trees and is used for controlling overfitting. The method adds branches to the tree iteratively from a single node until a condition is matched.

As each leaf branch is added, the loss reduction after the split is maximized (gain function). When it comes to training decision tree-based methods, one of the bottlenecks is iterating over all possible splits at each leaf. The GBDT classification models in this study for attack classification attempt to split the data into two methods, including Extreme Gradient Boosting (XGBoost) [40] and Light Gradient-Boosting Machine (LightGBM) [41].

XGBoost and LightGBM belong to the class GBDT. XGBoost algorithm minimizes the error of sequential models by learning a decision tree-based ensemble model according to a gradient-boosting framework. Due to the parallel implementation of XGBoost, sequential tree learning is efficient. It utilizes hardware resources efficiently and is implemented using the depth-first search-based approach to improve computational performance. Furthermore, it can penalize complex models using backward tree pruning, LASSO, and

================================================================================
Algorithm 1 Attack Classification and Response Execution
================================================================================
Input: x:        Sample collected by the data collector
Output:          attack_info, response
Procedure:       attack_classification_and_response

1:  for each x do
2:      if (x is not equal "normal behavior") do
            // Software warns user if abnormal
3:          send_an_alert(x)
            // Software generates the footprint
4:          AFP = AFP_extractor(x)
            // Footprint is used as input to ML model for a classification
5:          AttackType = model(AFP)
            // The ontology provides the attack detected information
6:          attack_info = ontology(AttackType)
            // Check for a response
7:          response = response(attack_info)
8:          if (response is not "NULL") do
                // Software launches a response if any
9:              execute(response)
10:         end-if
11:     end-if
12: end-of-for
End-of-procedure
================================================================================

Ridge regularization to reduce overfitting. It applies the distributed weighted Quantile Sketch algorithm to find optimal split points among weighted datasets. LightGBM [41] is a gradient-boosting method that uses GOSS (gradient-based one-side sampling) and EFB (Exclusive Feature Bundling, which is a near-lossless method to reduce the number of effective features) mutually. LightGBM relies on the histogram algorithm in the feature selection during the decision tree building and the selection of the split value. The original continuous feature values are binned using the histogram algorithm, and the LightGBM is constructed using these bins. It greatly reduces the time consumed in the split value selection and improves the efficiency of training and prediction.

Adaptive Boosting (Adaboost): Adaboost [42] is a learning algorithm that computes confidence scores for weak learners and optimizes the weight of each instance so that the next training iteration emphasizes the wrongly classified samples. It then combines each weak learner and the confidence score of each weak learner. The advantage of AdaBoost lies in the fact that many learners determine its classifications, so it results in classifications more accurate than a unique learner model. However, AdaBoost is vulnerable to noisy data, so it tends to introduce an overfitting problem when training.

Majority Voting (MV): A Majority Voting (MV) [43] is a scheme that aggregates the output from numerous models' predictions based on the majority. Let $\{ ( y_{11} , · · · y_{1 q} ) , · · · , ( y_{n 1} , · · · y_{nq} ) \}$ be the predictions of $q$ classification models on $n$ samples. The aggregation output $y_i$ of MV which can be computed by :

$$y_i = arg \sum_{q=1}^Q 1_{(y_{iq}=z)}, \tag{12}$$

where the ground-truth class label Y takes the values in $\{ 1 , · · · , Z \}$ , the indicator function is $1_{( · )}$ , and $1 _{( A )}$ is equal to $1$ when $A$ is true. If not, it is equal to 0.

## IV. THE ACR FRAMEWORK

This section identifies the key problems and limitations of existing real-time techniques for cyberattack classification and response. It then presents the design principles and implementation details of the proposed Ontology-Driven ACR Framework.

## A. EXECUTION PHASE

During the execution phase, models trained in the learning phase are used for attack classification. First, the monitoring tool continuously gathers data about the processes running on a computer system. The Attack Detection Tool then applies a denoising autoencoder to detect anomalies [34].

The denoising autoencoder learns to reconstruct normal data while minimizing reconstruction error, making them well-suited for identifying anomaly patterns that deviate from normal patterns. When an anomaly is detected, an alert is triggered. The monitoring tool responds by generating the AFP associated with the detected alert. The AFP will be fed into the attack classification ensemble to determine the specific attack type. Once identified, the ACR framework queries its ontology to retrieve the relevant attack attributes and recommended countermeasures. The ACR framework automatically executes the prescribed action to mitigate the classified attack if a response is required. The attack classification phase is illustrated in Algorithm 1, which aims to classify and respond according to the classified attack type. The algorithm begins by performing data collection of the currently running processes that are provided as a series of data samples (Step 1). In Step 2, the sample is evaluated to determine if it is normal or not based on anomaly detection in the attack detection tools. If the sample is not normal, (Step 3), it sets an alert. The current sample, represented by AFP, is used as input for the ML classification algorithm (Step 4), which can then make a prediction to determine the attack type (Step 5). Once the attack type is determined, the next step is to access all attack attributes associated with the detected attack type (Step 6). Then, the ontology was used to determine the appropriate automated response to the detected attack type (Step 7). In Steps 8 and 9, the mitigation actions are executed, if a response exists based on the observed information.

## B. ATTACK RESPONSE SELECTION

Our approach to implement automated response is based on creating an ontology based on CAPEC that can be searched automatically to provide all the attack attributes and appropriate responses for the attack type identified by the ML-based classification models. Our ontology development approach leverages the ontology presented in [6] that focused on how to share information about known security attack patterns. In their approach, they convert CAPEC information into an ontology that provides information related to any a specific attack pattern.

The ontology used in ACR extends the MITRE CAPEC structure by incorporating additional relationships that connect attack patterns to (1) runtime system behaviors represented by the Attack Footprint (AFP) and (2) predefined response actions. This adaptation transforms CAPEC from a static taxonomy into an actionable ontology capable of automated reasoning for real-time countermeasure selection.

## 1) CAPEC-BASED ONTOLOGY

In ontologies, properties can be characterized by various features defining the nature of the relationship between entities. A functional property ensures that each instance of the domain is related to at most one instance of the range, meaning each individual has a unique value for the property, such as a social security number uniquely identifying a person. An asymmetric property stipulates that if an individual A is related to an individual B via the property, then B cannot be related to A via the same property. An irreflexive property means no individual can be related to itself via the property. An inverse functional property ensures that if an individual is related to another via the property, the inverse relationship is unique. Lastly, a symmetric property ensures bidirectional relationship.

Having CAPEC information in an ontology allows access to valuable information, such as the vulnerabilities related to a specific attack type, the mitigation strategies, and response action, if it exists. It is important to note that for some attack types, CAPEC does not provide information for all their attack pattern attributes. Table 5 shows the ontology structure with five columns (i.e., domain, property restriction, property name, range, and characteristic) describing all the elements required for the ontology

c construction. In our ontology-based response approach, the complexity of the ontology implementation was reduced by following the Minimal Object Properties Principle to achieve faster query outputs.

Figure 3 shows the relationships among the attributes associated with any attack pattern. The solid lines indicate that the class has a connection to object properties (e.g., an attack pattern employs method, and an attack pattern has consequences). The dashed rounded rectangle signifies a relationship to data properties (e.g., an attack pattern has a name which is a string), linking the attack pattern to an ID, including recommended automated actions that can be taken for each attack type.

The domain of a property specifies the class types of possibly associated subjects using a subject-predicate-object relationship. For example, for the ''Attack pattern'' domain, the ''hasName'' property specifies that only instances of the class ''Attack pattern'' can have the ''hasName'' property. Existential restrictions, often referred to as ''some'', allow at least one property value to enter a particular class. However, universal restrictions, referred to as ''only'', allow values of a property that belongs to a certain class. When combined, existential and universal restrictions are obtained, ensuring that there must be at least one instance of the property and that all instances of the property must satisfy the condition (universal restriction). The range of a property in an ontology defines the class or data type to which the property's values must belong.

```mermaid
graph TD
    %% 1. Definisi Senarai Nod
    AP([Attack Pattern])
    TS(Typical Severity)
    C(Consequence)
    M(Method)
    SL(Skill level)
    SR(Skill required)
    LE(Likelihood of exploit)
    RR(Resources required)
    P(Prerequisites)
    CM(Countermeasure)
    V(Vulnerability)
    T(Target)
    S(String)
    I(Integer)

    %% 2. Styling Terus untuk Sempadan Putus-putus (Dashed Border)
    style S stroke-dasharray: 5 5
    style I stroke-dasharray: 5 5

    %% 3. Hubungan dari Attack Pattern (Pusat)
    AP -->|has typical severity| TS
    AP -->|has name| S
    AP -->|has id| I
    AP -->|has target| T
    AP -->|is worked against| V
    AP -->|has countermeasure| CM
    AP -->|has prerequisites| P
    AP -->|has resource required| RR
    AP -->|has likelihood of exploit| LE
    AP -->|has skill required| SR
    AP -->|has skill level| SL
    AP -->|employ| M
    AP -->|has consequences| C

    %% 4. Hubungan Antara Nod Sisi
    T -->|has vulnerability| V
    CM -->|work against| V
    SR -->|has skill level| SL
    
```

FIGURE 3. Attack pattern ontology from CAPEC features proposed by [6] showing relationship between attack patterns and features (and between features). These features were implemented to an ontology as information to suggest a response.


## 2) CONSEQUENCES

The ACR framework response selection is based on [34], which involves dynamically selecting and deploying optimal countermeasures in response to each type of cyberattacks. Our framework evaluates and selects countermeasures based on multiple objectives, considering attack damage costs, countermeasures positive effects, negative impacts, and deployment costs. However, CAPEC only offers guidelines for mitigating attacks rather than countering them. Therefore, to align with the CAPEC-based ontology outlined in [6], countermeasures should be incorporated based on the attack descriptions and CAPEC mitigation techniques. The identification of suitable countermeasures necessitates the involvement of a cybersecurity expert, as evident in the cases cited in [44], [45], [46], and [47]. The integration of CAPEC and ATT&amp;CK [7], [28], two robust and trusted frameworks, will be utilized to select the effective countermeasures, drawing on their specialized knowledge and tactics.

The following responses can be selected against an attack scenario: kill-process, delete-file, block-port, restart-network, reboot, and shut-down, just to name a few. Other possible responses to cyberattacks can later be added to the list of potential responses. The relationship between the attack type and the countermeasure will be explored in the further section Response Mechanism Testing.

```mermaid
flowchart LR
    %% ==========================================
    %% 1. KOTAK KIRI: ACR FRAMEWORK
    %% ==========================================
    subgraph ACR["ACR Framework"]
        direction TB
        
        subgraph AF["Attack Footprints"]
            of["🧬 Other footprints"]
            amf["🧬 Abuse msiexec footprint"]
        end
        
        ml["🧠 ML algorithm"]
        aba["⚙️ Anomaly Behavior Analysis"]
        co[("🗄️ CAPEC-based Ontology")]
    end

    %% ==========================================
    %% 2. KOTAK KANAN: SYSTEM
    %% ==========================================
    subgraph Sys["System"]
        direction TB
        
        dc["📊 Data Collector<br>(System Behavior)"]
        
        subgraph Vuln["Vulnerabilities"]
            c1["⚠️ CWE-246"]
            c2["⚠️ CWE-247"]
        end
        
        subgraph Resp["Responses"]
            pks["📜 Process killing Script<br>⚫ ⚫ ⚫"]
        end
        
        subgraph Mit["Mitigation"]
            lpms["📜 Least Privilege<br>Modification Script<br>⚫ ⚫ ⚫"]
        end
    end

    %% ==========================================
    %% 3. NOD LUARAN (ATTACK)
    %% ==========================================
    attack["💥 Abuse msiexec attack"]

    %% ==========================================
    %% 4. ALIRAN PROSES (LANGKAH 1 - 8)
    %% ==========================================
    dc -->|1. Monitoring| aba
    attack -->|2. Targets| c1
    aba -->|3. AFP| ml
    ml -->|4. Classification| AF
    ml -->|5. Detection| co
    co -->|6. Response Selection| pks
    pks -->|7. Countermeasure| attack
    co -->|8. Mitigation technique| lpms
    
```

FIGURE 4. ACR Framework implementation use case applied to msiexec attack scenario. Where the ACR framework runs in a separate system analyzing the information provided by the targeted system under Abuse msiexec attack.


Figure 4 shows an example behavior of the ACR framework when an attack is launched. The framework is continuously monitoring the system (1), then when an attack is launched targeting system vulnerabilities (e.g., msiexec attack) (2), the first stage of anomaly detection algorithm detects the anomalies and outputs the associated AFP data representing attacks (3). Then, the second stage performs a multiclassification to classify one of the attack scenarios (4), after that, detection is used to query (5) to obtain a response (6) on the CAPEC ontology, and a response is launched to counter (7) the attack, which in this case kills the process. Optionally, actions that mitigate the attack can be added (8).

## V. MAIN RESULTS

This section summarizes the key contributions and experimental outcomes of the proposed ACR framework. Detailed derivations and implementations are provided in Sections III and V.

A high dimensionality dataset from data collected from computer under cyberattacks were obtained as $X = \{ x_1 , x_2 , · · · , x_m \} ∈ R^{n × m}$ , and let $W$ denote the similarity matrix defined by cosine similarity in Eq. (3). The LaplacianScore (LS)-based feature selection minimizes the feature space to obtain our AFP., which optimally represent the intrinsic structure of the data.

A majority vote classifier was created from five ML models (RF, GBDT, SVM, XGBoost, LighGBM). Each base model $h_t ( x )$ in the ensemble has an error rate $ε < 0 . 5$ and assuming the errors are independent. The probability that the ensemble misclassifies an instance is bounded by
$$P_{(error)} \le e^{-2T(0.5-\bar{\varepsilon})^2} \tag{13}$$

| Domain                      | Property Restriction | Property Name                | Range                       | Characteristic                      |
| :-------------------------- | :------------------- | :--------------------------- | :-------------------------- | :---------------------------------- |
| Attack pattern              | NA                   | hasName                      | String                      | Functional                          |
| Attack pattern              | NA                   | hasID                        | Integer                     | Functional                          |
| Attack pattern              | NA                   | hasNumberOfOccurredAttacks   | Integer                     | Functional                          |
| Attack pattern              | NA                   | Execution flow               | Literal                     | Functional                          |
| Attack pattern              | NA                   | Status                       | String                      | Functional                          |
| Attack pattern              | NA                   | Version                      | String                      | Functional                          |
| Attack pattern              | Only                 | hasRelatedPattern            | Attack pattern              | Symmetric; Irreflexive              |
| Attack pattern              | Only Some            | hasTarget                    | Target                      | Functional; Asymmetric; Irreflexive |
| Target                      | Some                 | isTargetOf                   | Attack pattern              | Inverse functional; Asymmetric      |
| Target                      | Only                 | hasVulnerabilities           | Vulnerability               | Asymmetric; Irreflexive             |
| Vulnerability               | Only                 | isVulnerabilitiesOf          | Target                      | Asymmetric; Irreflexive             |
| Attack pattern              | Some                 | hasPrerequisites             | Prerequisite                | Asymmetric; Irreflexive             |
| Prerequisite                | Some                 | isPrerequisitesOf            | Attack pattern              | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | hasResourceRequired          | Resources required          | Asymmetric; Irreflexive             |
| Resources required          | Some                 | isResourceRequiredOf         | Attack pattern              | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | hasSkillOrKnowledgeRequired  | Skill or knowledge required | Asymmetric; Irreflexive             |
| Skill or knowledge required | Some                 | isSkillOrKnowledgeRequiredOf | Attack pattern              | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | hasSkillOrKnowledgeLevel     | Skill or knowledge level    | Asymmetric; Irreflexive             |
| Skill or knowledge level    | Some                 | isSkillOrKnowledgeLevelOf    | Attack pattern              | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | exploit                      | Vulnerability               | Asymmetric; Irreflexive             |
| Vulnerability               | Some                 | isExploitedBy                | Attack pattern              | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | employ                       | Method                      | Asymmetric; Irreflexive             |
| Method                      | Some                 | isEmployedBy                 | Attack pattern              | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | hasConsequences              | Consequence                 | Asymmetric; Irreflexive             |
| Consequence                 | Some                 | isConsequenceOf              | Attack pattern              | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | isWorkedAgainst              | Countermeasure              | Asymmetric; Irreflexive             |
| Countermeasure              | Some                 | workAgainst                  | Attack pattern              | Asymmetric; Irreflexive             |
| Vulnerability               | Some                 | isWorkedAgainst              | Countermeasure              | Asymmetric; Irreflexive             |
| Countermeasure              | Some                 | workAgainst                  | Vulnerability               | Asymmetric; Irreflexive             |
| Attack pattern              | Only Some            | hasTypicalSeverity           | TypicalSeverity             | Asymmetric; Irreflexive             |
| Typical Severity            | Some                 | isTypicalSeverityOf          | Attack pattern              | Asymmetric; Irreflexive             |

TABLE 5. CAPEC-based ontology relationship description [6].

where $T$ is the number of base learners and $\bar{\varepsilon} = \frac{1}{T} \sum_{t=1}^T \varepsilon_t.$ . This provides the theoretical exponential convergence of classification accuracy as more base learners are aggregated, supporting the ensemble strategy used in the ACR framework.

To further evaluate the effectiveness of the ensemble classification models, the performance was quantified using standard metrics derived from the confusion matrix, including True Positives (TP), False Positives (FP), True Negatives (TN), and False Negatives (FN). These parameters enable a comprehensive assessment of both detection capability and classification accuracy. The corresponding evaluation metrics

were computed as follows :

$$\text{Accuracy} = \frac{\text{TP} + \text{TN}}{\text{TP} + \text{TN} + \text{FP} + \text{FN}} \tag{14}$$

$$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}} \tag{15}$$

$$\text{Recall} = \frac{\text{TP}}{\text{TP} + \text{FN}} \tag{16}$$

$$\text{F1 - Score} = 2 \times \frac{\text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}} \tag{17}$$

Accuracy represents the overall correctness of the classification model, while precision and recall respectively measure the model's reliability in predicting positive instances and its sensitivity to true attack detections. The F1-score provides a harmonic balance between precision and recall, offering a robust metric for evaluating model performance when dealing with imbalanced datasets. These indicators were used to assess the capability of the ACR framework to minimize false alarms while maximizing accurate detection of cyberattack types.

An ontology was created from CAPEC. Let O = ⟨ C , P , I ⟩ denote the CAPEC-based ontology and let R be the set of reasoning rules for automated response. If every α ∈ R is logically entailed by the ontology axioms, ∀ α ∈ R , O | H α , then all inferences are sound; that is, every automatically generated countermeasure corresponds to a valid CAPEC relationship. This ontology enables the system to reason about relationships among cyber threats and automatically determines appropriate responses based on established security knowledge. By formalizing these associations, the AFP, the classifier and the CAPEC ontology ensures that every automated decision is consistent with known attack and defense mappings, enhancing the accuracy, transparency, and reliability of the response process within the ACR framework.

Extensive experiments conducted on a four-node testbed confirm the practical effectiveness of the proposed approach. The framework achieved a classification accuracy of 99.13% F1-score across 16 attack types, with an average response latency of 4 seconds from detection to automated mitigation. It maintained a false-positive rate below 0.07%, significantly outperforming rule-based and manual systems. In addition, the framework demonstrated real-time processing efficiency. These results verify that the proposed ACR framework achieves fast, accurate, and autonomous cyberattack classification and response suitable for large-scale enterprise environments.

## VI. EXPERIMENTAL RESULTS AND EVALUATION

In our experimental evaluation, the attacks described in Attack Scenario Description subsection were launched. AnAutoencoder-based anomaly behavior analysis unit developed by our research team as the Attack Detection Tool [34] was used to detect attacks and generate an alert, which will be analyzed by the ML-based attack classification

model. When an alert is received, an AFP associated with the alert is generated. The two-stage ML algorithm was applied as discussed in Attack Classification Model subsection in Section III. Once the attack type is identified, the ontology is used to demonstrate the feasibility of the ACR framework, an experimental testbed was developed using four computers with identical specifications. Each system ran Windows 10 Enterprise (build 19045, 64-bit) on a Dell OptiPlex 3050 workstation. The hardware configuration included an Intel Core i5-7500 CPU @ 3.40GHz, 16 GB of RAM, and a 1 TB hard drive, providing a stable computational environment that ensured consistency and reproducibility of the experimental results. The computers were used as the host for launching the attack scenarios described in Subsection Attack Scenario Description in Section III. In this section, the performance of the ACR framework is evaluated. First, the Random Forest, LightGBM, XGBoost, SVM, and AdaBoost models were utilized to analyze their performance for attack classification using the collected data. Their performance was optimized through hyperparameter tuning and ensemble.

| Attack Type            | Estimated Number of Samples |
| :--------------------- | :-------------------------- |
| service installation   | ~8,400                      |
| cookies stealing       | ~7,800                      |
| network discovery      | ~6,000                      |
| shellcode VBA          | ~5,100                      |
| mavinject              | ~6,300                      |
| ransomware             | ~6,200                      |
| process injection      | ~6,700                      |
| malicious copy         | ~6,500                      |
| invoke app bypass      | ~6,700                      |
| invoke html app        | ~5,900                      |
| exfiltration http      | ~6,500                      |
| automated exfiltration | ~6,500                      |
| application discovery  | ~6,600                      |
| abuse rundll32         | ~6,400                      |
| abuse regsvr           | ~6,500                      |
| abuse msiexec          | ~6,400                      |
FIGURE 5. Data distribution for data collected by each attack scenario.


Additionally, the feasibility of clustering attack scenarios by appropriate countermeasures was validated to obtain the final model. Furthermore, the framework's latency and overhead were measured across various attack scenarios to assess the runtime efficiency between the attack and the response launching. Finally, the framework's performance was compared with related studies. These experiments showcased the ACR framework's effectiveness in accurately detecting, classifying, and responding to cyberattacks.

## A. MACHINE LEARNING MODEL EVALUATION

Using the cyberattack scenarios, all the 16 cyberattacks were launched resulting in 104,672 samples represented by 152 features. For each attack type about 6 hours of data (a total amount of 96 hours) was collected. The class distribution of each attack type in the experimental datasets is shown in Figure 5.

Experiments for hyperparameter tunning and accuracy report on Table 6 and Table 2 were made using Python 3.8 in one of the same local computers after data was collected. The dataset was randomly split, resulting in 90% of the dataset being used for training and 10% of the dataset being used for testing. To avoid ML learns relationships between date time and the attack behavior, datetime feature is omitted from ML analysis. Once the dataset is analyzed, hyperparameter tuning was applied to test a combination of different hyperparameters and seek the best performance for the ML models. Further, the predictions of different models are aggregated using a majority voting scheme.

| Model    | Hyperparameters                         | Best Model |
| :------- | :-------------------------------------- | :--------- |
| RF       | criterion: gini, entropy                | entropy    |
| RF       | n_estimators: 100, 500, 1000, 2000      | 1000       |
| RF       | max_depth: 10, 20, 30, 40, 50, None     | 10         |
| LightGBM | n_estimators: 100, 500, 1000            | 500        |
| LightGBM | num_leaves: 2, 6, 10, 20, 30            | 6          |
| LightGBM | learning_rate: 0.001, 0.01, 0.1         | 0.01       |
| XGBoost  | n_estimators: 100, 250, 500, 1000, 2000 | 250        |
| XGBoost  | max_depths: 2, 6, 10                    | 2          |
| XGBoost  | learning_rate: 0.01, 0.1, 0.1           | 0.1        |
| SVM      | C: 1.0, 0.1, 0.01                       | 1          |
| SVM      | kernel: poly, rbf                       | rbf        |
| SVM      | degree: 3, 4, 5                         | 3          |
| AdaBoost | algorithm: SAMME, SAMME.R               | SAMME.R    |
| AdaBoost | n_estimators: 100, 500, 1000            | 100        |
| AdaBoost | learning_rate: 0.001, 0.01, 0.1         | 0.01       |

TABLE 6. Best model selection by hyperparameter tuning.

Table 6 shows the hyperparameters, and the values that were swapped for each model. For the RF model, the criteria parameter was swept in {gini, entropy}, the number of estimators in {100, 500, 1000, 2000}, and the max-depth parameter in {10, 20, 30, 40, 50, None}. For LightGBM, the inspect hyperparameters were the number of estimators in {100, 500, 1000}, the number of leaves in {2, 6, 10, 20, 30}, and the learning rate in {0.001, 0.01, 0.1}. For the XGBoost, the number of estimators in {100, 250, 500, 1000, 2000} were examined, max depths parameter in {2, 6, 10}, and learning rate in {0.01, 0.1, 0.1}. For SVM, regularization parameter C in {1.0, 0.1, 0.01} was tested, the kernel parameter in {poly, rbf}, and the degree parameter in {3, 4, 5}. For Adaboost, the hyperparameters, including algorithm in {SAMME, SAMME.R}, the number of estimators in {100, 500, 1000}, and learning rate in {0.001, 0.01, 0.1} were inspected. The hyperparameter with the best performance was selected for each model.

The best model is used to create the MV-based ensemble algorithm used in the ACR framework that has achieved the best results because of its ability to correct errors in its ensemble members. Diverse classifiers were selected, including RF, LightGBM, XGBoost, SVM, and AdaBoost. When using only one type of classifier with different hyperparameters in an ensemble, all classifiers in ensemble would produce similar output and errors. This lack of diversity in errors making it impossible to correct mistakes effectively. Hence, for a successful ensemble, it is crucial that each classifier produces different errors so that such a diversity, which can benefit the ensemble, utilizes the strengths of each classifier and addresses individual mistakes, improving overall performance.

Table 7 shows the results of the precision, recall, and F1 score achieved by each one of the models and majority vote ensemble model. MV-based ensemble algorithm got a slightly improvement for the three metrics.

| Model    | Precision  | Recall     | F1 score   |
| :------- | :--------- | :--------- | :--------- |
| RF       | 0.9897     | 0.9897     | 0.9897     |
| XGBoost  | 0.9899     | 0.9899     | 0.9899     |
| LightGBM | 0.9905     | 0.9904     | 0.9904     |
| SVM      | 0.9865     | 0.9859     | 0.9859     |
| Adaboost | 0.7566     | 0.8111     | 0.7729     |
| **MV**   | **0.9913** | **0.9913** | **0.9913** |

TABLE 7. Experimental results of the machine learning models.

Figure 6 shows the accountability of each model against each attack scenario in a confusion matrix. As presented, the results of AdaBoost are significantly lower because it fails to distinguish process-injection attack from other attack types such as abuse-msiexec, abuse-rundll32, and abuse-regsvr attacks. Additionally, it is difficult to distinguish application-window-discovery attacks such as abuserundll32, ransomware, and automated-exfiltration. Further, it is hard to tell the difference between cookies-stealing and ransomware, invoke-app-path-bypass, service-installation, abuse-rundll32, and automated-exfiltration. Furthermore, all tree ensemble-based methods could not differentiate between cookies-stealing and ransomware attacks. As for SVM, it also fails to distinguish process-injection from other attacks, such as abuse-msiexec, abuse-rundll32, and abuseregsvr. Moreover, SVM has trouble distinguishing between cookies-stealing and ransomware, malicious-copy and abuserundll32, and automated-exfiltration and abuse-rundll32 attacks. Except for confusion about cookies-stealing, the MV algorithm can effectively classify other attacks, and its performance is better than any single model such as RF, LightGBM, XGBoost, SVM, and AdaBoost.

## B. ATTACK TYPE EVALUATION

The final step of the ACR framework is launching the appropriate responses to detected attacks. The responses in Table 8 were selected based on CAPEC attack pattern information. This last step enhances the efficiency and effectiveness of the incident response by promptly identifying the grouped attack type and implementing proven countermeasures, thereby minimizing damage and recovery time.

Attack classification improves understanding of attack patterns and enhances our capability to predict future attacks. Furthermore, it enables faster and more accurate automated responses. The performance can be improved by grouping several attack types that have similar counter measures.

Figure 7 shows the resulting five group types that have similar responses, evaluated by 10-fold cross-validation with an accuracy of 0.9896. The data were split 90% for training and 10% for testing. Each attack was labeled by the description of the attack. The attacks were grouped as follows:

- Type 0 contains abuse msiexec, abuse regsvr, and abuse rundll32.

FIGURE 6. The results of ML-based attack classification. (a) The confusion matrix of RF. (b) The confusion matrix of lightGBM. (c) The confusion matrix of XGBoost. (d) The confusion matrix of SVM.(e) The confusion matrix of Adaboost. (f) The confusion matrix of Majority Vote models.

FIGURE 7. 10-fold validation for attack scenarios. Attack type 0 contains abuse msiexec, abuse regsvr and abuse rundll32. Attack type 1 contains invoke app path bypass, process injection, shellcode VBA, service installation, invoke html app, application window discovery, mavinject. Attack type 2 contains automated exfiltration, exfiltration http and cookies stealing. Attack type 3 contains only ransomware. Attack type 4 malicious copy and network discovery.


- Type 1 contains invoke app path bypass, process injection, shellcode VBA, service installation, invoke HTML app, application window discovery, mavinject.
- Type 2 contains automated exfiltration, exfiltration http and cookies stealing.
- Type 3 contains only ransomware.
- Type 4 contains malicious copy and network discovery.

## C. RESPONSE MECHANISM TESTING

Table 8 shows the average latency to detect each attack scenario. Transmission is the time spent in collecting and preprocessing the raw data measurements and sending them to the ML pipeline. ML pipeline execution represents the time taken to analyze the AFP data to produce a classification. Latency is the overall time the ACR framework requires to identify the attack. All measurements are in milliseconds. The analysis reveals variations in transmission times, execution times, and latencies across different attack scenarios. Among the scenarios, ''invoke app path bypass'' exhibited the highest latency and took around 4940 ms, whereas ''abuse msiexec'' demonstrated the lowest latency and took 2032 ms. These fluctuations in latency underscore the diverse impact of attack types on system performance, as well as the varying execution times of machine learning models.

Upon detecting an attack, the ACR framework system first displays the attack pattern information and attempts to counter the attack by launching the response for that attack type that is retrieved from the ontology.

## VII. DISCUSSION

The experimental evaluation presented in Section VI demonstrates that the proposed ACR framework effec-

| Attack scenario              | Transmission time (ms) | ML pipeline execution time (ms) | Latency (ms) | Response        |
| :--------------------------- | :--------------------: | :-----------------------------: | :----------: | :-------------- |
| invoke app path bypass       |          4515          |               425               |     4940     | remove file     |
| ransomware                   |          4625          |               295               |     4920     | reboot          |
| process injection            |          4192          |               455               |     4647     | remove file     |
| shellcode VBA                |          4082          |               406               |     4488     | remove file     |
| service installation         |          3863          |               398               |     4261     | remove file     |
| exfiltration http            |          3716          |               444               |     4160     | block port      |
| network discovery            |          3702          |               437               |     4139     | restart network |
| invoke html app              |          3684          |               454               |     4138     | remove file     |
| abuse regsvr                 |          3667          |               431               |     4098     | kill process    |
| automated exfiltration       |          3641          |               378               |     4019     | block port      |
| application window discovery |          3556          |               399               |     3955     | remove file     |
| cookies stealing             |          3081          |               402               |     3483     | block port      |
| mavinject                    |          2375          |               431               |     2806     | remove file     |
| abuse rundll32               |          2062          |               405               |     2467     | kill process    |
| malicious copy               |          1838          |               423               |     2261     | restart network |
| abuse msiexec                |          1575          |               457               |     2032     | kill process    |

TABLE 8. ACR framework implementation performance.

tively integrates machine learning and ontology reasoning to achieve accurate and timely cyberattack classification and response. As illustrated in Table 7, the MV ensemble-based classification model outperformed individual classifiers by achieving a 99.13% F1-score across the attack types, validating the effectiveness of the two-stage ensemble learning strategy. Figure 6(f) further shows that the false-positive rate remained below 0.07%, confirming the reliability and robustness of the classification process. Additionally, the performance analysis summarized in Table 8 reveals that the average response latency was approximately 4 seconds, indicating that the framework can operate efficiently in real-time environments without introducing significant computational overhead.

Compared to existing ML- or rule-based frameworks, the proposed ACR system demonstrates superior accuracy, substantially lower false positive rate, and faster response latency. These improvements stem from the combined use of the AFP behavioral features, ensemble ML classification, and ontology-driven reasoning that eliminates the need for human intervention during attack mitigation. Despite its strong performance, certain limitations remain. As new attack techniques emerge, the ontology must be regularly updated to maintain consistency with evolving threat landscapes.

```
Datetime
LMS.exe_num_handles
LMS.exe_paged_pool
LMS.exe_pagefile
LMS.exe_peak_paged_pool
LMS.exe_peak_pagefile
LMS.exe_peak_wset
LMS.exe_user
OfficeClickToRun.exe_paged_pool
OfficeClickToRun.exe_peak_nonpaged_pool
SecurityHealthService.exe_num_handles
SecurityHealthService.exe_paged_pool
SecurityHealthService.exe_pagefile
SecurityHealthService.exe_peak_nonpaged_pool
SecurityHealthService.exe_peak_pagefile
SecurityHealthService.exe_peak_wset
SecurityHealthService.exe_read_bytes
SecurityHealthService.exe_read_count
SecurityHealthService.exe_user
SecurityHealthService.exe_write_bytes
SecurityHealthService.exe_write_count
SecurityHealthSystray.exe_ionice
SecurityHealthSystray.exe_nonpaged_pool
SecurityHealthSystray.exe_num_handles
SecurityHealthSystray.exe_paged_pool
SecurityHealthSystray.exe_pagefile
SecurityHealthSystray.exe_peak_pagefile
SecurityHealthSystray.exe_peak_wset
SecurityHealthSystray.exe_rss
SecurityHealthSystray.exe_system
SecurityHealthSystray.exe_user
SgrmBroker.exe_num_handles
SgrmBroker.exe_peak_paged_pool
SgrmBroker.exe_peak_pagefile
SgrmBroker.exe_peak_wset
ShellExperienceHost.exe_ionice
ShellExperienceHost.exe_num_handles
ShellExperienceHost.exe_paged_pool
ShellExperienceHost.exe_pagefile
ShellExperienceHost.exe_peak_pagefile
ShellExperienceHost.exe_peak_wset
ShellExperienceHost.exe_system
ShellExperienceHost.exe_user
StartMenuExperienceHost.exe_peak_nonpaged_pool
calc.exe_nice
calc.exe_num_handles
ctfmon.exe_ionice
ctfmon.exe_num_handles
ctfmon.exe_paged_pool
ctfmon.exe_pagefile
ctfmon.exe_peak_nonpaged_pool
ctfmon.exe_peak_pagefile
ctfmon.exe_peak_wset
ctfmon.exe_rss
explorer.exe_peak_wset
lsass.exe_connections_info
lsass.exe_num_handles
lsass.exe_paged_pool
lsass.exe_pagefile
lsass.exe_peak_nonpaged_pool
lsass.exe_peak_paged_pool
lsass.exe_peak_pagefile
lsass.exe_peak_wset
mimikatz.exe_peak_nonpaged_pool
mshta.exe_other_count
msiexec.exe_connections_info
powershell.exe_connections_info
powershell.exe_ionice
powershell.exe_nice
powershell.exe_num_handles
powershell.exe_num_page_faults
powershell.exe_other_count
powershell.exe_paged_pool
powershell.exe_pagefile
powershell.exe_peak_nonpaged_pool
powershell.exe_peak_pagefile
powershell.exe_peak_wset
powershell.exe_private
powershell.exe_read_bytes
powershell.exe_read_count
powershell.exe_rss
powershell.exe_system
powershell.exe_user
powershell.exe_vms
powershell.exe_write_bytes
powershell.exe_write_count
powershell.exe_wset
python.exe_connections_info
regsvr32.exe_num_handles
ruby.exe_connections_info
ruby.exe_num_handles
ruby.exe_paged_pool
ruby.exe_pagefile
ruby.exe_peak_nonpaged_pool
ruby.exe_peak_paged_pool
ruby.exe_peak_pagefile
ruby.exe_peak_wset
rundll32.exe_num_handles
services.exe_connections_info
services.exe_memory_percent
services.exe_nonpaged_pool
services.exe_num_handles
services.exe_paged_pool
services.exe_pagefile
services.exe_peak_nonpaged_pool
services.exe_peak_pagefile
services.exe_peak_wset
sihost.exe_ionice
sihost.exe_num_handles
sihost.exe_paged_pool
sihost.exe_pagefile
sihost.exe_peak_nonpaged_pool
sihost.exe_peak_pagefile
sihost.exe_peak_wset
smss.exe_pagefile
smss.exe_peak_pagefile
smss.exe_peak_wset
smss.exe_rss
smss.exe_system
spoolsv.exe_connections_info
spoolsv.exe_num_handles
spoolsv.exe_paged_pool
spoolsv.exe_pagefile
spoolsv.exe_peak_nonpaged_pool
spoolsv.exe_peak_pagefile
spoolsv.exe_peak_wset
spoolsv.exe_system
spoolsv.exe_user
suspicious_name_cnt
taskhostw.exe_ionice
taskhostw.exe_num_handles
taskhostw.exe_paged_pool
taskhostw.exe_peak_wset
wininit.exe_connections_info
wininit.exe_num_handles
wininit.exe_paged_pool
wininit.exe_pagefile
wininit.exe_peak_nonpaged_pool
wininit.exe_peak_pagefile
wininit.exe_peak_wset
wininit.exe_rss
wininit.exe_system
wininit.exe_user
winlogon.exe_num_handles
winlogon.exe_paged_pool
winlogon.exe_pagefile
winlogon.exe_peak_nonpaged_pool
winlogon.exe_peak_pagefile
winlogon.exe_peak_wset
winlogon.exe_system
winlogon.exe_user
label
```

## TABLE 9.

Overall, the ACR framework demonstrates the feasibility of combining data-driven and knowledge-driven techniques to achieve autonomous and trustworthy cyber defense. The integration of machine learning with CAPEC ontology reasoning establishes a foundation for intelligent, explainable, and adaptive security mechanisms capable of real-time attack mitigation.

## VIII. CONCLUSION

This paper presented an Ontology-Driven Attack Classification and Automated Response (ACR) framework that aimed to eliminate the dependency on manual attack analysis and decision-making in cybersecurity operations. The primary objective has been to develop an intelligent and automated mechanism that could classify attack types with high accu-

## REFERENCES

- [1] (2024). 2024 Unit 42 Incident Response Report . Accessed: Aug. 8, 2024. [Online]. Available: https://www.paloaltonetworks.com/ content/dam/pan/en\_US/assets/pdf/reports/2024-unit42-incidentresponse-report.pdf
- [2] FBI. (2023). 2023 Internet Crime Report . [Online]. Available: https://w ww.ic3.gov/Media/PDF/AnnualReport/2023\_IC3Report.pdf
- [3] (2024). APWG Q1 Report: Phone-Based Phishing Grows Explosively, Shifting the Cybercrime Threatscape . [Online]. Available: https://do cs.apwg.org/reports/apwg\_trends\_report\_q1\_2024.pdf
- [4] S. Razaulla, C. Fachkha, C. Markarian, A. Gawanmeh, W. Mansoor, B. C. M. Fung, and C. Assi, ''The age of ransomware: A survey on the evolution, taxonomy, and research directions,'' IEEE Access , vol. 11, pp. 40698-40723, 2023, doi: 10.1109/ACCESS.2023. 3268535.
- [5] E. Sabev, G. Pavlova, R. Trifonov, K. Raynova, and G. Tsochev, ''Analysis of practical cyberattack scenarios for wind farm SCADA systems,'' in Proc. Int. Conf. Automatics Informat. (ICAI) , Varna, Bulgaria, Sep. 2021, pp. 420-424, doi: 10.1109/icai52893.2021.9639550.
- [6] Y. Zhu. (Aug. 2015). Attack Pattern Ontology: A Common Language for Attack Information Sharing Between Organizations . [Online]. Available: https://repository.tudelft.nl/islandora/object/uuid%3A611583f1-b2004851-915e-76a43c42fd46
- [7] Common Attack Pattern Enumeration and Classification (CAPEC) . Accessed: May 17, 2012. [Online]. Available: http://capec.mitre.org/
- [8] Z. Song, Y. Tian, and J. Zhang, ''Similarity analysis of ransomware attacks based on ATT&amp;CK matrix,'' IEEE Access , vol. 11, pp. 111378111388, 2023, doi: 10.1109/ACCESS.2023.3322427.
- [9] T. Wang, S. Qin, and K. P. Chow, ''Towards vulnerability types classification using pure self-attention: A common weakness enumeration based approach,'' in Proc. IEEE 24th Int. Conf. Comput. Sci. Eng. (CSE) , Shenyang, China, Oct. 2021, pp. 146-153, doi: 10.1109/CSE53436.2021.00030.
- [10] X. Bao, T. Gu, L. Chang, Z. Xu, and L. Li, ''Knowledge-based interactive postmining of user-preferred co-location patterns using ontologies,'' IEEE Trans. Cybern. , vol. 52, no. 9, pp. 9467-9480, Sep. 2022, doi: 10.1109/TCYB.2021.3054923.

<!-- image -->

<!-- image -->

## FIGURE 8.

racy and invoke the most appropriate responses based on formalized attack knowledge.

To fulfill this objective, the study employed a multi-stage methodology: first, constructing the Attack Footprint (AFP) data structure to extract and represent essential behavioral features from system; second, training an ensemble of machine learning models to perform attack classification using AFPs; and third, developing a CAPEC-based ontology that captured detailed attack attributes, such as methods, indicators of compromise, mitigations, and response strategies, to support automated reasoning and response generation.

Through comprehensive experimentation, the ACR framework demonstrated 99% classification accuracy and rapid response execution with around 4 seconds, proving its capability to enhance the effectiveness and efficiency of cyber defense operations. The framework offered a scalable and adaptive approach to run-time attack management by unifying machine learning and ontology-based reasoning. Future work has been planned to enrich the ontology with dynamic threat intelligence and to enable context-aware response optimization for evolving attack scenarios.

## APPENDIX A FEATURE LIST AFTER PREPROCESS

See Table 9

## APPENDIX B BOXPLOT FOR ABUSE MSIEXEC AFP

See Fig 8

<!-- image -->

- [11] S. Acharya, Y. Dvorkin, and R. Karri, ''Causative cyberattacks on online learning-based automated demand response systems,'' IEEE Trans. Smart Grid , vol. 12, no. 4, pp. 3548-3559, Jul. 2021, doi: 10.1109/TSG.2021.3067896.
- [12] S. Dong, H. Su, Y. Xia, F. Zhu, X. Hu, and B. Wang, ''A comprehensive survey on authentication and attack detection schemes that threaten it in vehicular ad-hoc networks,'' IEEE Trans. Intell. Transp. Syst. , vol. 24, no. 12, pp. 13573-13602, Dec. 2023, doi: 10.1109/TITS.2023. 3297527.
- [13] H. Holm, ''Signature based intrusion detection for zero-day attacks: (Not) a closed chapter?'' in Proc. 47th Hawaii Int. Conf. Syst. Sci. , Waikoloa, HI, USA, Jan. 2014, pp. 4895-4904, doi: 10.1109/HICSS.2014.600.
- [14] C. Xenofontos, I. Zografopoulos, C. Konstantinou, A. Jolfaei, M. K. Khan, and K.-K.-R. Choo, ''Consumer, commercial, and industrial IoT (in)security: Attack taxonomy and case studies,'' IEEE Internet Things J. , vol. 9, no. 1, pp. 199-221, Jan. 2022, doi: 10.1109/JIOT.2021. 3079916.
- [15] M. Zaoui, B. Yousra, S. Yassine, M. Yassine, and O. Karim, ''A comprehensive taxonomy of social engineering attacks and defense mechanisms: Toward effective mitigation strategies,'' IEEE Access , vol. 12, pp. 7222472241, 2024, doi: 10.1109/ACCESS.2024.3403197.
- [16] N. Z. Gorment, A. Selamat, L. K. Cheng, and O. Krejcar, ''Machine learning algorithm for malware detection: Taxonomy, current challenges, and future directions,'' IEEE Access , vol. 11, pp. 141045-141089, 2023, doi: 10.1109/ACCESS.2023.3256979.
- [17] T. S. Riera, J.-R.-B. Higuera, J. B. Higuera, J.-J.-M. Herraiz, and J.-A.S. Montalvo, ''A new multi-label dataset for Web attacks CAPEC classification using machine learning techniques,'' Comput. Secur. , vol. 120, Sep. 2022, Art. no. 102788, doi: 10.1016/j.cose.2022.102788.
- [18] Q. Tian, C. Guang, C. Wenchao, and W. Si, ''A lightweight residual networks framework for DDoS attack classification based on federated learning,'' in Proc. IEEE Conf. Comput. Commun. Workshops (INFOCOM WKSHPS) . BC, Canada: IEEE, May 2021, pp. 1-6, doi: 10.1109/INFOCOMWKSHPS51825.2021.9484622.
- [19] H. Yuan, S. Wang, J. Bi, J. Zhang, and M. Zhou, ''Hybrid and spatiotemporal detection of cyberattack network traffic in cloud data centers,'' IEEE Internet Things J. , vol. 11, no. 10, pp. 18035-18046, May 2024, doi: 10.1109/JIOT.2024.3360294.
- [20] Ismail, M. I. Mohmand, H. Hussain, A. A. Khan, U. Ullah, M. Zakarya, A. Ahmed, M. Raza, I. U. Rahman, and M. Haleem, ''A machine learning-based classification and prediction technique for DDoS attacks,'' IEEE Access , vol. 10, pp. 21443-21454, 2022, doi: 10.1109/ACCESS.2022.3152577.
- [21] K. M. K. Raghunath, V. V. Kumar, M. Venkatesan, K. K. Singh, T. R. Mahesh, and A. Singh, ''XGBoost regression classifier (XRC) model for cyber attack detection and classification using inception V4,'' J. Web Eng. , pp. 1295-1322, Apr. 2022, doi: 10.13052/jwe1540-9589.21413.
- [22] G. Ahmadi-Assalemi, H. Al-Khateeb, G. Epiphaniou, and A. Aggoun, ''Super learner ensemble for anomaly detection and cyber-risk quantification in industrial control systems,'' IEEE Internet Things J. , vol. 9, no. 15, pp. 13279-13297, Aug. 2022, doi: 10.1109/JIOT.2022.3144127.
- [23] L. A. C. Ahakonye, C. I. Nwakanma, J.-M. Lee, and D.-S. Kim, ''Agnostic CH-DTtechniquefor SCADAnetworkhigh-dimensional data-aware intrusion detection system,'' IEEEInternet Things J. , vol. 10, no. 12, pp. 1034410356, Jun. 2023, doi: 10.1109/JIOT.2023.3237797.
- [24] K. Hughes, K. McLaughlin, and S. Sezer, ''Towards intrusion response Intel,'' in Proc. IEEE Int. Conf. Cyber Secur. Resilience (CSR) , Russia, Jul. 2021, pp. 337-342, doi: 10.1109/CSR51186.2021.9527957.
- [25] C. Merritt and V. Y. Yoon, ''The employer perspective of managing access to federated systems and the need for an ontological approach,'' IEEE Trans. Eng. Manag. , vol. 70, no. 3, pp. 877-893, Mar. 2023, doi: 10.1109/TEM.2020.2998741.
- [26] A. Smirnov, T. Levashova, A. Ponomarev, and N. Shilov, ''Methodology for multi-aspect ontology development: Ontology for decision support based on human-machine collective intelligence,'' IEEE Access , vol. 9, pp. 135167-135185, 2021, doi: 10.1109/ACCESS.2021.3116870.
- [27] Atomic Red Team. (2018). Ed Canary . [Online]. Available: https://github.com/redcanaryco/atomic-red-team
- [28] (2022). MITRE ATT&amp;CK . [Online]. Available: https://attack.mitre.org/
- [29] Cybersecurity and Infrastructure Security Agency. (Feb. 17, 2021). AA21048A: AppleJeus: Analysis of North Korea's Cryptocurrency Malware . Accessed: Jan. 20, 2025. [Online]. Available: https://www.cisa.gov/newsevents/cybersecurity-advisories/aa21-048a
- [30] M. Stockley. (Jun. 22, 2023). Kimsuky APT Continues To Target South Korean Government Using AppleSeed Backdoor . Accessed: Jan. 20, 2025. [Online]. Available: https://www.threatdown.com/blog/kimsukyapt-continues-to-target-south-korean-government-using-appleseedbackdoor/
- [31] MITRE. (Dec. 28, 2022). APT38 . Accessed: Jan. 20, 2025. [Online]. Available: https://attack.mitre.org/groups/G1039/
- [32] Statista. Annual Ransomware Revenue Worldwide 2016-2023 . Accessed: Jan. 20, 2025. [Online]. Available: https://www.statista.com/statistics/1 410498/ransomware-revenue-annual/
- [33] X. He, D. Cai, and P. Niyogi, ''Laplacian score for feature selection,'' in Proc. Adv. Neural Inf. Process. Syst. , vol. 18, 2005, pp. 507-514.
- [34] S. Shao, P. Satam, S. Satam, K. Al-Awady, G. Ditzler, and S. Hariri, ''Multi-layer mapping of cyberspace for intrusion detection,'' in Proc. IEEE/ACS18th Int. Conf. Comput. Syst. Appl. (AICCSA) , Nov. 2021, pp. 18, doi: 10.1109/AICCSA53542.2021.9686823.
- [35] (Jan. 7, 2021). About WMI-Win32 Apps . [Online]. Available: https://docs.microsoft.com/en-us/windows/win32/wmisdk/about-wmi
- [36] M. X. Low, T. T. V. Yap, W. K. Soo, H. Ng, V. T. Goh, J. J. Chin, and T. Y. Kuek, ''Comparison of label encoding and evidence counting for malware classification,'' J. Syst. Manage. Sci. , vol. 12, no. 6, pp. 17-30, 2022.
- [37] Md. J. Islam, S. Ahmad, F. Haque, M. B. I. Reaz, M. A. S. Bhuiyan, and Md. R. Islam, ''Application of min-max normalization on subject-invariant EMGpattern recognition,'' IEEE Trans. Instrum. Meas. , vol. 13, no. 1, pp. 1063-1095, Jan. 2012.
- [38] BiauGérard, ''Analysis of a random forests model,'' J. Mach. Learn. Res. , vol. 13, p. 1, 2012.
- [39] C.-C. Chang and C.-J. Lin, ''LIBSVM: A library for support vector machines,'' ACM Trans. Intell. Syst. Technol. , vol. 2, no. 3, pp. 1-27, Apr. 2011.
- [40] T. Chen and C. Guestrin, ''XGBoost: A scalable tree boosting system,'' in Proc. 22nd ACM SIGKDD Int. Conf. Knowl. Discovery Data Mining , Aug. 2016, pp. 785-794.
- [41] G. Ke, Q. Meng, T. Finley, T. Wang, W. Chen, W. Ma, Q. Ye, and T-Y. Liu, ''Lightgbm: A highly efficient gradient boosting decision tree,'' in Proc. Adv. Neural Inf. Process. Syst. , 2017, pp. 3146-3154.
- [42] A. Shahraki, M. Abbasi, and Ø. Haugen, ''Boosting algorithms for network intrusion detection: A comparative evaluation of real AdaBoost, gentle AdaBoost and modest AdaBoost,'' Eng. Appl. Artif. Intell. , vol. 94, Sep. 2020, Art. no. 103770.
- [43] N. Jamali and C. Sammut, ''Majority voting: Material classification by tactile sensing using surface texture,'' IEEE Trans. Robot. , vol. 27, no. 3, pp. 508-521, Jun. 2011.
- [44] A. Shameli-Sendi, H. Louafi, W. He, and M. Cheriet, ''Dynamic optimal countermeasure selection for intrusion response system,'' IEEE Trans. Dependable Secure Comput. , vol. 15, no. 5, pp. 755-770, Sep. 2018, doi: 10.1109/TDSC.2016.2615622.
- [45] A. Elahraf et al., ''A framework for dynamic composition and management of emergency response processes,'' IEEE Trans. Services Comput. , vol. 15, no. 4, pp. 2018-2031, Jul. 2022, doi: 10.1109/TSC.2020.3030211.
- [46] C. Onwubiko and K. Ouazzane, ''SOTER: A playbook for cybersecurity incident management,'' IEEE Trans. Eng. Manag. , vol. 69, no. 6, pp. 37713791, Dec. 2022, doi: 10.1109/TEM.2020.2979832.
- [47] G. Ahn, J. Jang, S. Choi, and D. Shin, ''Research on improving cyber resilience by integrating the zero trust security model with the MITRE ATT&amp;CK matrix,'' IEEE Access , vol. 12, pp. 89291-89309, 2024, doi: 10.1109/ACCESS.2024.3417182.

