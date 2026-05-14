import json
import os

groups = {
    "marketplace-services.json": [
        "home.json", "about-us.json", "b2bexchange.json", 
        "businessdirectory.json", "businessstrategydevelopment.json", 
        "digitalarchitecture.json", "client.json"
    ],
    "promotions-hub.json": [
        "marketingsuite.json", "hotdeals.json", "premiumpromotions.json", 
        "promotionalmaterials.json", "flyer.json", "priceplans.json"
    ],
    "operations-engagement.json": [
        "faq.json", "appointment.json", "contact-us.json", 
        "eventlogistics.json", "news.json", "talentpipeline.json"
    ],
    "legal-policies.json": [
        "privacypolicy.json", "termsandconditions.json", "disclaimers.json"
    ]
}

output_dir = "consolidated"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

for master_file, file_list in groups.items():
    combined_content = []
    for filename in file_list:
        if os.path.exists(filename):
            with open(filename, 'r') as f:
                try:
                    data = json.load(f)
                    combined_content.append({"source": filename, "data": data})
                except Exception as e:
                    print(f"Error reading {filename}: {e}")
    
    with open(os.path.join(output_dir, master_file), 'w') as f:
        json.dump(combined_content, f, indent=4)
    print(f"✅ Created {master_file} with {len(combined_content)} components.")

print("\nAll files consolidated in the 'consolidated' folder!")
