import pandas as pd
df_json = pd.read_json(r"C:\Users\Maria\Desktop\portifolio\Trabalho_Final_Microserviços\data\nike_discounts.json")
df_json.to_csv(r"C:\Users\Maria\Desktop\portifolio\Trabalho_Final_Microserviços\data\nike_discounts.csv", index = False)