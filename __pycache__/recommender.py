#!/usr/bin/env python
# coding: utf-8

# In[1]:


import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Load dataset
df = pd.read_csv("amazon.csv")

# Fill missing values
df["product_name"] = df["product_name"].astype(str).fillna("")

# Safely add description if it exists
if "description" in df.columns:
    df["description"] = df["description"].astype(str).fillna("")
    df["text"] = df["product_name"] + " " + df["description"]
else:
    df["text"] = df["product_name"]

# Vectorize text
tfidf = TfidfVectorizer(stop_words="english")
tfidf_matrix = tfidf.fit_transform(df["text"])

# Compute cosine similarity matrix
cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

# Recommendation function
def get_recommendations(product_name, top_n=5):
    product_name = product_name.lower()
    matches = df[df["product_name"].str.lower().str.contains(product_name)]

    if matches.empty:
        return []

    idx = matches.index[0]
    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)[1:top_n+1]
    product_indices = [i[0] for i in sim_scores]

    return df[["product_name", "category", "discounted_price"]].iloc[product_indices].to_dict(orient="records")


# In[ ]:




