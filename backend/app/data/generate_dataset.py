"""
Reproducible synthetic dataset generator for Petition Triage Engine.
Generates 240 multilingual citizen petitions (English, Tamil, Hindi, Telugu)
with ground-truth department, urgency, and duplicate group labels.
Fixed random seed = 42. No real citizen personal information is used.
"""
import random
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any

SEED = 42

DEPARTMENTS_DATA = [
    {"name": "Water Supply", "code": "WTR", "description": "Drinking water pipelines, borewells, contamination, and water tankers", "sla_hours": 24},
    {"name": "Roads and Infrastructure", "code": "RDS", "description": "Potholes, damaged roads, bridges, streetlights, and footpaths", "sla_hours": 72},
    {"name": "Electricity", "code": "ELC", "description": "Power outages, damaged transformers, hanging live wires, and voltage issues", "sla_hours": 12},
    {"name": "Sanitation", "code": "SAN", "description": "Garbage collection, overflowing drains, sewage leaks, and public toilets", "sla_hours": 24},
    {"name": "Healthcare", "code": "HLT", "description": "Primary health centers, medicine shortages, ambulance delays, and vector control", "sla_hours": 6},
    {"name": "Police", "code": "POL", "description": "Law and order, theft, traffic violations, street safety, and noise complaints", "sla_hours": 4},
    {"name": "Education", "code": "EDU", "description": "Government school facilities, teacher vacancies, and mid-day meal quality", "sla_hours": 96},
    {"name": "Agriculture", "code": "AGR", "description": "Irrigation canals, fertilizer supply, crop damage assessment, and MSP", "sla_hours": 72},
    {"name": "Transport", "code": "TRN", "description": "Public bus frequency, bus shelter repairs, and route connectivity", "sla_hours": 48},
    {"name": "Revenue", "code": "REV", "description": "Land records, patta/khata corrections, certificates, and property tax", "sla_hours": 120},
]

SYNTHETIC_NAMES = [
    "Aarav Kumar", "Priya Sharma", "Karthik Raja", "Lakshmi Narayanan",
    "Suresh Babu", "Ananya Iyer", "Vikram Reddy", "Meena Devi",
    "Ramesh Nair", "Divya Krishnan", "Prakash Verma", "Sangeetha Moorthy",
    "Harish Gowda", "Kavitha Subramanian", "Nikhil Joshi", "Padma Rao",
    None, None,  # Some anonymous submissions
]

LOCATIONS = [
    "Ward 14, Anna Nagar",
    "Sector 9, Gandhi Road",
    "Block C, Kukatpally",
    "Zone 3, T. Nagar",
    "Ward 7, Rajajinagar",
    "Colony 2, Madhapur",
    "Ward 22, Adyar",
    "Sector 4, Indiranagar",
    "Main Bazaar, Secunderabad",
    "Ward 11, Velachery",
    "Panchayat 5, Tambaram",
    "Old Town, Mylapore",
]

LOCATION_COORDS = {
    "Ward 14, Anna Nagar": (13.0850, 80.2101),
    "Sector 9, Gandhi Road": (13.0620, 80.2450),
    "Block C, Kukatpally": (17.4948, 78.3996),
    "Zone 3, T. Nagar": (13.0418, 80.2341),
    "Ward 7, Rajajinagar": (12.9982, 77.5530),
    "Colony 2, Madhapur": (17.4483, 78.3915),
    "Ward 22, Adyar": (13.0012, 80.2565),
    "Sector 4, Indiranagar": (12.9784, 77.6408),
    "Main Bazaar, Secunderabad": (17.4399, 78.4983),
    "Ward 11, Velachery": (12.9815, 80.2180),
    "Panchayat 5, Tambaram": (12.9249, 80.1000),
    "Old Town, Mylapore": (13.0368, 80.2676),
}

# English templates: (department, urgency, title, description)
ENGLISH_TEMPLATES = [
    # Water Supply
    ("Water Supply", "HIGH", "Severe drinking water contamination in {loc}", "Dirty sewage-mixed water has been coming through household taps in {loc} for the past 3 days. Several children and elderly residents have fallen sick with stomach infections. Immediate pipeline inspection and clean water tankers are urgently needed."),
    ("Water Supply", "HIGH", "Main water pipeline burst flooding street in {loc}", "A major underground drinking water pipeline burst near {loc} this morning, wasting thousands of liters of water and flooding nearby homes. Please dispatch an emergency repair crew immediately."),
    ("Water Supply", "MEDIUM", "Irregular municipal water supply for two weeks in {loc}", "Residents of {loc} are receiving municipal tap water only once in four days and at very low pressure. Families are struggling to meet daily needs and request restored alternate-day supply."),
    ("Water Supply", "LOW", "Request for new public handpump maintenance in {loc}", "The community handpump near the park in {loc} has a loose handle and squeaks loudly, though water still flows. Please schedule routine maintenance when a technician is available."),
    # Roads and Infrastructure
    ("Roads and Infrastructure", "HIGH", "Collapsed culvert and deep crater on main road in {loc}", "Heavy rain washed away a culvert on the main arterial road in {loc}, leaving a 6-foot crater without barricades. Two motorists were injured last night. Urgent barricading and road restoration required."),
    ("Roads and Infrastructure", "MEDIUM", "Multiple deep potholes causing traffic jams in {loc}", "The stretch of road in {loc} has developed dozens of deep potholes over the last month, slowing down ambulances and school buses. Requesting resurfacing and patching work."),
    ("Roads and Infrastructure", "MEDIUM", "Non-functional streetlights along main stretch in {loc}", "Twelve consecutive streetlights in {loc} have been non-functional for ten days, making evening commutes unsafe for pedestrians and women."),
    ("Roads and Infrastructure", "LOW", "Faded zebra crossing near school gate in {loc}", "The pedestrian zebra crossing paint in front of the primary school in {loc} has faded over time. Requesting fresh road marking paint for better visibility."),
    # Electricity
    ("Electricity", "HIGH", "Live electric wire snapped and lying on road in {loc}", "A high-tension overhead power cable snapped during strong winds in {loc} and is sparking on the wet pavement. This poses an immediate electrocution hazard to pedestrians. Cut power and repair immediately."),
    ("Electricity", "HIGH", "Transformer fire and complete blackout in {loc}", "The distribution transformer near {loc} caught fire and exploded an hour ago, leaving 400 households and a clinic without power. Urgent fire safety check and transformer replacement needed."),
    ("Electricity", "MEDIUM", "Frequent voltage fluctuations damaging appliances in {loc}", "Severe voltage drops and surges have been occurring every evening in {loc} for the past week, burning out fans and refrigerators. Please inspect the feeder line."),
    ("Electricity", "LOW", "Request to trim tree branches near power line in {loc}", "Overgrown neem tree branches are touching the insulated service wire in {loc}. Requesting preventive trimming before the monsoon season."),
    # Sanitation
    ("Sanitation", "HIGH", "Overflowing raw sewage entering homes in {loc}", "The main underground sewer line in {loc} is completely blocked, causing raw sewage to back up into ground-floor houses and creating an acute health hazard. Immediate desilting jetting machine needed."),
    ("Sanitation", "MEDIUM", "Uncollected garbage piles attracting stray dogs in {loc}", "Municipal garbage collection vans have not visited {loc} for five days. Waste bins are overflowing onto the street, causing foul odor and breeding mosquitoes."),
    ("Sanitation", "LOW", "Public toilet door latch broken in {loc}", "One of the cubicle door latches in the public convenience center at {loc} is broken and needs replacement during routine upkeep."),
    # Healthcare
    ("Healthcare", "HIGH", "Dengue outbreak and shortage of fever medicines at PHC in {loc}", "Over 30 residents in {loc} have developed high fever and suspected dengue symptoms this week, but the local Primary Health Center has run out of paracetamol, IV fluids, and platelet testing kits. Emergency medical supplies and fogging required."),
    ("Healthcare", "HIGH", "Ambulance response delayed by over 90 minutes in {loc}", "During a cardiac emergency in {loc}, the 108 ambulance took over 90 minutes to arrive due to vehicle unavailability. Requesting immediate deployment of a functional ambulance unit."),
    ("Healthcare", "MEDIUM", "Irregular doctor attendance at clinic in {loc}", "The government dispensary in {loc} often opens two hours late and lacks a regular pediatrician on Tuesdays and Fridays. Patients wait in long queues."),
    ("Healthcare", "LOW", "Request for routine mosquito fogging schedule in {loc}", "Standing rainwater near the empty plot in {loc} may breed mosquitoes. Requesting preventive larvicide spraying this month."),
    # Police
    ("Police", "HIGH", "Chain snatching and night-time mugging incidents in {loc}", "Three violent chain-snatching and mobile theft incidents occurred this week near the bus stop in {loc} after 9 PM. Residents are terrified. Immediate night patrolling and CCTV monitoring requested."),
    ("Police", "HIGH", "Illegal bar and late-night brawl threatening families in {loc}", "An unauthorized liquor outlet in {loc} operates past midnight, leading to daily drunken brawls and harassment of passersby. Urgent police raid and action required."),
    ("Police", "MEDIUM", "Heavy trucks violating no-entry hours in {loc}", "Commercial sand lorries are speeding through narrow residential lanes in {loc} during school hours despite the no-entry sign. Requesting traffic police deployment."),
    ("Police", "LOW", "Request for loudspeaker volume check during weekend events in {loc}", "A community hall in {loc} occasionally plays music slightly past 10 PM on weekends. Requesting a polite advisory to follow noise norms."),
    # Education
    ("Education", "HIGH", "Leaking roof and exposed wiring in government school at {loc}", "The ceiling of Class 5 at the government middle school in {loc} is dripping rainwater onto electrical switchboards, endangering 45 students. Urgent structural and electrical repair needed."),
    ("Education", "MEDIUM", "Shortage of mathematics and science teachers in {loc}", "Students at the high school in {loc} have not had a regular mathematics teacher for three months, affecting board exam preparation."),
    ("Education", "LOW", "Request for additional library books in school at {loc}", "The school library in {loc} needs updated storybooks and science encyclopedias for middle school students."),
    # Agriculture
    ("Agriculture", "HIGH", "Canal breach flooding standing paddy crops in {loc}", "The irrigation canal bund near {loc} breached overnight, submerging over 80 acres of ready-to-harvest paddy fields. Immediate bund repair and crop loss survey required."),
    ("Agriculture", "MEDIUM", "Urea and DAP fertilizer shortage at cooperative society in {loc}", "Farmers in {loc} have been queuing since 5 AM at the agricultural society for DAP fertilizer, but stocks are exhausted during peak sowing week."),
    ("Agriculture", "LOW", "Request for soil health card testing camp in {loc}", "Local farmers in {loc} would benefit from a soil testing camp before the next rabi sowing season."),
    # Transport
    ("Transport", "MEDIUM", "Morning peak-hour bus overcrowding on route serving {loc}", "The 8:15 AM bus serving {loc} is severely overcrowded, forcing students and office-goers to hang on footboards. Requesting two additional morning trips."),
    ("Transport", "LOW", "Damaged roof sheet on bus shelter in {loc}", "One asbestos sheet on the bus stop shelter in {loc} is cracked and leaks during rain. Please replace it."),
    # Revenue
    ("Revenue", "MEDIUM", "Delay of 4 months in land patta mutation in {loc}", "My online application for patta name transfer for a residential plot in {loc} has been pending verification at the taluk office for four months without updates."),
    ("Revenue", "LOW", "Typographical error in property tax assessment receipt in {loc}", "There is a minor spelling mistake in the street name on my property tax receipt for {loc}. Requesting correction in the portal."),
]

# Tamil templates
TAMIL_TEMPLATES = [
    ("Water Supply", "HIGH", "{loc} பகுதியில் குடிநீரில் கழிவுநீர் கலப்பு", "{loc} பகுதியில் கடந்த மூன்று நாட்களாக குழாயில் வரும் குடிநீரில் கழிவுநீர் கலந்து துர்நாற்றம் வீசுகிறது. குழந்தைகள் மற்றும் முதியவர்களுக்கு உடல்நலக் குறைவு ஏற்பட்டுள்ளது. உடனடியாக குழாயை சரி செய்து சுத்தமான குடிநீர் வழங்க வேண்டும்."),
    ("Water Supply", "MEDIUM", "{loc} பகுதியில் குடிநீர் விநியோகம் சீரற்றதாக உள்ளது", "{loc} தெருவில் வாரத்திற்கு ஒருமுறை மட்டுமே குடிநீர் வருகிறது. அதுவும் குறைந்த அழுத்தத்தில் வருவதால் பொதுமக்கள் மிகவும் சிரமப்படுகின்றனர்."),
    ("Electricity", "HIGH", "{loc} பகுதியில் மின்கம்பி அறுந்து சாலையில் விழுந்துள்ளது", "{loc} பிரதான சாலையில் காற்றால் உயரழுத்த மின்கம்பி அறுந்து தீப்பொறி பறக்கிறது. பொதுமக்கள் உயிருக்கு ஆபத்து உள்ளது. உடனடியாக மின்சாரத்தை துண்டித்து சரி செய்யவும்."),
    ("Electricity", "MEDIUM", "{loc} பகுதியில் அடிக்கடி மின்வெட்டு மற்றும் மின்னழுத்த குறைபாடு", "{loc} பகுதியில் தினமும் மாலை நேரத்தில் மின்னழுத்த ஏற்றத்தாழ்வு ஏற்பட்டு வீட்டு உபயோகப் பொருட்கள் பழுதாகின்றன."),
    ("Sanitation", "HIGH", "{loc} பகுதியில் கழிவுநீர் சாக்கடை நிரம்பி வீடுகளுக்குள் புகுந்துள்ளது", "{loc} பகுதியில் பாதாள சாக்கடை அடைப்பு ஏற்பட்டு கழிவுநீர் சாலையிலும் வீடுகளுக்குள்ளும் செல்கிறது. தொற்றுநோய் பரவும் அபாயம் உள்ளது. உடனடி நடவடிக்கை தேவை."),
    ("Sanitation", "MEDIUM", "{loc} பகுதியில் குப்பைகள் அள்ளப்படாமல் குவிந்துள்ளன", "{loc} பகுதியில் கடந்த ஐந்து நாட்களாக குப்பை வண்டி வராததால் குப்பைகள் குவிந்து துர்நாற்றம் வீசுகிறது."),
    ("Roads and Infrastructure", "HIGH", "{loc} சாலையில் பெரிய பள்ளம் ஏற்பட்டு விபத்து அபாயம்", "{loc} சாலையில் மழையால் பெரிய பள்ளம் உருவாகியுள்ளது. நேற்று இரவு இருசக்கர வாகன ஓட்டிகள் விழுந்து காயமடைந்தனர். உடனே தடுப்பு வேலி அமைத்து சாலையை சீரமைக்கவும்."),
    ("Healthcare", "HIGH", "{loc} ஆரம்ப சுகாதார நிலையத்தில் காய்ச்சல் மருந்து தட்டுப்பாடு", "{loc} பகுதியில் டெங்கு காய்ச்சல் பரவி வருகிறது. ஆனால் அரசு மருத்துவமனையில் மருந்துகளும் ரத்த பரிசோதனை வசதியும் இல்லை. உடனடி மருத்துவ உதவி தேவை."),
    ("Police", "HIGH", "{loc} பகுதியில் இரவு நேரத்தில் வழிப்பறி கொள்ளை", "{loc} பேருந்து நிறுத்தம் அருகே இரவு நேரத்தில் நகை மற்றும் செல்போன் பறிப்பு சம்பவங்கள் அதிகரித்துள்ளன. இரவு ரோந்து காவலர்களை நியமிக்க வேண்டும்."),
    ("Transport", "MEDIUM", "{loc} வழித்தடத்தில் காலை நேர பேருந்துகள் குறைவாக உள்ளன", "{loc} பகுதியில் இருந்து பள்ளி மற்றும் அலுவலகம் செல்லும் நேரத்தில் போதிய அரசு பேருந்துகள் இயக்கப்படவில்லை."),
]

# Hindi templates
HINDI_TEMPLATES = [
    ("Water Supply", "HIGH", "{loc} में पीने के पानी में सीवर का गंदा पानी आ रहा है", "{loc} क्षेत्र में पिछले तीन दिनों से नल के पानी में सीवर की गंदगी मिल रही है। कई बच्चे बीमार पड़ गए हैं। कृपया तुरंत पाइपलाइन की जांच कर स्वच्छ पानी का टैंकर भेजें।"),
    ("Water Supply", "MEDIUM", "{loc} में पिछले दो सप्ताह से अनियमित जलापूर्ति", "{loc} कॉलोनी में पानी बहुत कम दबाव से और चार दिन में एक बार आ रहा है। नियमित जलापूर्ति बहाल की जाए।"),
    ("Electricity", "HIGH", "{loc} में बिजली का तार टूटकर सड़क पर गिरा है", "{loc} मुख्य मार्ग पर तेज हवा से हाई-वोल्टेज बिजली का तार टूटकर गिर गया है और चिंगारियां निकल रही हैं। जान का गंभीर खतरा है, तुरंत बिजली काटकर मरम्मत करें।"),
    ("Electricity", "HIGH", "{loc} में ट्रांसफार्मर जलने से पूरी बस्ती में अंधेरा", "{loc} के पास लगा ट्रांसफार्मर एक घंटे पहले जल गया जिससे 300 घरों और क्लिनिक की बिजली बंद है। तुरंत नया ट्रांसफार्मर लगाया जाए।"),
    ("Sanitation", "HIGH", "{loc} में सीवर ओवरफ्लो होकर घरों में घुस रहा है", "{loc} में मुख्य सीवर लाइन जाम होने से गंदा पानी घरों में भर रहा है और बीमारी फैलने का खतरा है। तुरंत सफाई मशीन भेजी जाए।"),
    ("Roads and Infrastructure", "MEDIUM", "{loc} की मुख्य सड़क पर गहरे गड्ढे और स्ट्रीट लाइट बंद", "{loc} की सड़क पर बड़े गड्ढे हो गए हैं और स्ट्रीट लाइट भी खराब है जिससे रोज दुर्घटनाएं हो रही हैं। सड़क की मरम्मत करवाई जाए।"),
    ("Healthcare", "HIGH", "{loc} स्वास्थ्य केंद्र में डेंगू और दवाइयों की कमी", "{loc} में डेंगू के मामले तेजी से बढ़ रहे हैं लेकिन प्राथमिक स्वास्थ्य केंद्र में बुखार की दवा और जांच किट उपलब्ध नहीं हैं।"),
    ("Police", "HIGH", "{loc} में रात के समय लूटपाट और सुरक्षा की समस्या", "{loc} बस स्टैंड के पास रात 9 बजे के बाद चेन स्नेचिंग और मोबाइल लूट की घटनाएं बढ़ गई हैं। कृपया तुरंत पुलिस गश्त बढ़ाई जाए।"),
    ("Agriculture", "HIGH", "{loc} में नहर टूटने से धान की फसल जलमग्न", "{loc} के पास सिंचाई नहर का तटबंध टूटने से 60 एकड़ खड़ी फसल डूब गई है। तुरंत मरम्मत और मुआवजा सर्वेक्षण कराया जाए।"),
    ("Revenue", "MEDIUM", "{loc} में जमीन के नामांतरण (म्यूटेशन) में चार महीने की देरी", "{loc} में मेरी जमीन के नामांतरण का आवेदन तहसील कार्यालय में चार महीने से लंबित है। कृपया शीघ्र निस्तारण करें।"),
]

# Telugu templates
TELUGU_TEMPLATES = [
    ("Water Supply", "HIGH", "{loc} లో త్రాగునీటిలో మురుగునీరు కలుస్తోంది", "{loc} ప్రాంతంలో గత మూడు రోజులుగా కుళాయి నీటిలో మురుగునీరు కలిసి వస్తోంది. పిల్లలు అనారోగ్యానికి గురవుతున్నారు. వెంటనే పైపులైన్ మరమ్మత్తు చేసి శుభ్రమైన నీటి ట్యాంకర్ పంపండి."),
    ("Electricity", "HIGH", "{loc} లో విద్యుత్ తీగ తెగి రోడ్డుపై పడింది", "{loc} ప్రధాన రహదారిపై హై-వోల్టేజ్ విద్యుత్ తీగ తెగిపడి మంటలు వస్తున్నాయి. ప్రజల ప్రాణాలకు ప్రమాదం ఉంది. వెంటనే కరెంట్ ఆపి మరమ్మత్తు చేయండి."),
    ("Sanitation", "HIGH", "{loc} లో డ్రైనేజీ పొంగి ఇళ్లలోకి మురుగునీరు వస్తోంది", "{loc} లో ప్రధాన డ్రైనేజీ మూసుకుపోయి మురుగునీరు ఇళ్లలోకి వస్తోంది. అంటువ్యాధులు ప్రబలే ప్రమాదం ఉంది. తక్షణమే శుభ్రం చేయించండి."),
    ("Roads and Infrastructure", "MEDIUM", "{loc} రహదారిపై భారీ గుంతలు మరియు వీధి దీపాలు లేవు", "{loc} ప్రధాన రోడ్డుపై పెద్ద గుంతలు పడి వాహనదారులు ఇబ్బంది పడుతున్నారు. వీధి దీపాలు కూడా వెలగడం లేదు."),
    ("Healthcare", "HIGH", "{loc} ప్రాథమిక ఆరోగ్య కేంద్రంలో మందుల కొరత", "{loc} ప్రాంతంలో డెంగ్యూ జ్వరాలు పెరుగుతున్నాయి కానీ ఆసుపత్రిలో మందులు మరియు పరీక్షల కిట్లు లేవు. వెంటనే మందులు పంపండి."),
    ("Police", "HIGH", "{loc} లో రాత్రి వేళల్లో దొంగతనాలు పెరిగాయి", "{loc} బస్ స్టాప్ వద్ద రాత్రి వేళల్లో చైన్ స్నాచింగ్ మరియు మొబైల్ దొంగతనాలు జరుగుతున్నాయి. వెంటనే పోలీసు గస్తీ ఏర్పాటు చేయండి."),
    ("Education", "MEDIUM", "{loc} ప్రభుత్వ పాఠశాలలో ఉపాధ్యాయుల కొరత", "{loc} ఉన్నత పాఠశాలలో మూడు నెలలుగా గణిత ఉపాధ్యాయుడు లేక విద్యార్థులు ఇబ్బంది పడుతున్నారు."),
    ("Transport", "MEDIUM", "{loc} మార్గంలో ఉదయం వేళ బస్సుల కొరత", "{loc} నుండి నగరానికి ఉదయం పూట బస్సులు సరిపోక విద్యార్థులు, ఉద్యోగులు తీవ్ర ఇబ్బంది పడుతున్నారు."),
]


def generate_synthetic_petitions(total_count: int = 240) -> List[Dict[str, Any]]:
    rng = random.Random(SEED)
    base_date = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)
    records: List[Dict[str, Any]] = []

    # Create 15 intentional duplicate / recurring groups (~45 petitions)
    duplicate_groups = [
        ("DUP-GRP-01", "Water Supply", "HIGH", "Ward 14, Anna Nagar", "contaminated_water"),
        ("DUP-GRP-02", "Electricity", "HIGH", "Sector 9, Gandhi Road", "snapped_wire"),
        ("DUP-GRP-03", "Sanitation", "HIGH", "Block C, Kukatpally", "sewage_overflow"),
        ("DUP-GRP-04", "Roads and Infrastructure", "MEDIUM", "Zone 3, T. Nagar", "potholes"),
        ("DUP-GRP-05", "Healthcare", "HIGH", "Ward 7, Rajajinagar", "dengue_phc"),
        ("DUP-GRP-06", "Police", "HIGH", "Main Bazaar, Secunderabad", "night_mugging"),
        ("DUP-GRP-07", "Water Supply", "MEDIUM", "Ward 11, Velachery", "irregular_water"),
        ("DUP-GRP-08", "Electricity", "HIGH", "Colony 2, Madhapur", "transformer_fire"),
        ("DUP-GRP-09", "Sanitation", "MEDIUM", "Ward 22, Adyar", "uncollected_garbage"),
        ("DUP-GRP-10", "Roads and Infrastructure", "HIGH", "Sector 4, Indiranagar", "collapsed_culvert"),
        ("DUP-GRP-11", "Transport", "MEDIUM", "Panchayat 5, Tambaram", "bus_overcrowding"),
        ("DUP-GRP-12", "Agriculture", "HIGH", "Old Town, Mylapore", "canal_breach"),
    ]

    # Map duplicate themes to matching templates across languages
    def find_matching_templates(dept: str, urg: str):
        matches = []
        for lang, tlist in [
            ("English", ENGLISH_TEMPLATES),
            ("Tamil", TAMIL_TEMPLATES),
            ("Hindi", HINDI_TEMPLATES),
            ("Telugu", TELUGU_TEMPLATES),
        ]:
            for t in tlist:
                if t[0] == dept and t[1] == urg:
                    matches.append((lang, t))
        if not matches:
            for lang, tlist in [("English", ENGLISH_TEMPLATES)]:
                for t in tlist:
                    if t[0] == dept:
                        matches.append((lang, t))
        return matches

    # 1. Generate duplicate groups (3 petitions per group = 36 petitions, 24 train / 12 eval)
    for idx, (grp_id, dept, urg, loc, _) in enumerate(duplicate_groups):
        matches = find_matching_templates(dept, urg)
        for member_idx in range(3):
            lang, tmpl = matches[member_idx % len(matches)]
            title = tmpl[2].format(loc=loc)
            desc = tmpl[3].format(loc=loc)
            if member_idx == 1 and lang == "English":
                title = f"Repeated complaint: {title}"
                desc = desc + " Multiple neighbors in the same street are also affected by this issue."
            days_ago = rng.randint(0, 14)
            submitted_at = base_date - timedelta(days=days_ago, hours=rng.randint(0, 23))
            split = "eval" if (idx >= 8 and member_idx >= 1) or (idx < 8 and member_idx == 2) else "train"
            base_lat, base_lon = LOCATION_COORDS[loc]
            # Small jitter (~10-40m) so same-location complaints fall within 100m
            lat = round(base_lat + rng.uniform(-0.00025, 0.00025), 6)
            lon = round(base_lon + rng.uniform(-0.00025, 0.00025), 6)
            records.append({
                "title": title,
                "citizen_name": rng.choice(SYNTHETIC_NAMES),
                "description": desc,
                "original_language": lang,
                "location": loc,
                "latitude": lat,
                "longitude": lon,
                "submitted_at": submitted_at,
                "ground_truth_department": dept,
                "ground_truth_urgency": urg,
                "ground_truth_duplicate_group": grp_id,
                "dataset_split": split,
            })

    # 2. Generate remaining unique petitions up to total_count
    lang_pool = (
        [("English", ENGLISH_TEMPLATES)] * 12
        + [("Tamil", TAMIL_TEMPLATES)] * 3
        + [("Hindi", HINDI_TEMPLATES)] * 3
        + [("Telugu", TELUGU_TEMPLATES)] * 2
    )

    remaining = total_count - len(records)
    for i in range(remaining):
        lang, tmpl_list = rng.choice(lang_pool)
        dept, urg, title_tmpl, desc_tmpl = rng.choice(tmpl_list)
        loc = rng.choice(LOCATIONS)
        title = title_tmpl.format(loc=loc)
        desc = desc_tmpl.format(loc=loc)
        # Add slight realistic variation so non-duplicates remain distinct
        variations = [
            " Kindly acknowledge and share a tracking update.",
            " Residents have signed a joint request for prompt resolution.",
            " Please assign an inspecting officer at the earliest.",
            " This has been causing inconvenience to commuters and families.",
            "",
        ]
        desc = desc + rng.choice(variations)
        days_ago = rng.randint(0, 29)
        submitted_at = base_date - timedelta(days=days_ago, hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        # Ensure ~60 total in eval split
        eval_count = sum(1 for r in records if r["dataset_split"] == "eval")
        split = "eval" if eval_count < 60 and (i % 4 == 0) else "train"

        base_lat, base_lon = LOCATION_COORDS[loc]
        lat = round(base_lat + rng.uniform(-0.00025, 0.00025), 6)
        lon = round(base_lon + rng.uniform(-0.00025, 0.00025), 6)
        records.append({
            "title": title,
            "citizen_name": rng.choice(SYNTHETIC_NAMES),
            "description": desc,
            "original_language": lang,
            "location": loc,
            "latitude": lat,
            "longitude": lon,
            "submitted_at": submitted_at,
            "ground_truth_department": dept,
            "ground_truth_urgency": urg,
            "ground_truth_duplicate_group": None,
            "dataset_split": split,
        })

    # Sort chronologically so duplicate detection sees earlier petitions first
    records.sort(key=lambda r: r["submitted_at"])
    return records
