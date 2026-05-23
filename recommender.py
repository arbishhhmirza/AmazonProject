#!/usr/bin/env python
# coding: utf-8

# In[1]:


import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from surprise import Dataset, Reader, KNNBasic

# Load and clean data
df = pd.read_csv("amazon.csv")

df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
df = df.dropna(subset=['rating'])
df['rating'] = df['rating'].astype(float)

# Product mapping
product_map = df.dropna(subset=['product_name']).drop_duplicates('product_id')
product_map = product_map.set_index('product_id')['product_name'].to_dict()

# Train collaborative filtering model
reader = Reader(rating_scale=(1, 5))
data = Dataset.load_from_df(df[['user_id', 'product_id', 'rating']], reader)
trainset = data.build_full_trainset()
model = KNNBasic(sim_options={'user_based': True})
model.fit(trainset)

# Prepare for content-based recommendations
df['product_name_clean'] = df['product_name'].astype(str).str.lower().str.strip()
tfidf = TfidfVectorizer(stop_words='english')
tfidf_matrix = tfidf.fit_transform(df['product_name_clean'])
cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)
indices = pd.Series(df.index, index=df['product_name_clean']).drop_duplicates()

def get_user_recommendations(user_id, n=5):
    all_items = df['product_id'].unique()
    rated_items = df[df['user_id'] == user_id]['product_id'].unique()
    unseen_items = [item for item in all_items if item not in rated_items]

    predictions = []
    for item_id in unseen_items:
        try:
            pred = model.predict(user_id, item_id)
            predictions.append((item_id, pred.est))
        except:
            continue

    top_n = sorted(predictions, key=lambda x: x[1], reverse=True)[:n]
    result = [(product_map.get(pid, pid), round(score, 2)) for pid, score in top_n]
    return result

def get_product_recommendations(user_id):
    user_product_matrix = df.pivot_table(index='user_id', columns='product_id', values='rating')
    user_sim = cosine_similarity(user_product_matrix.fillna(0))
    user_sim_df = pd.DataFrame(user_sim, index=user_product_matrix.index, columns=user_product_matrix.index)

    if user_id not in user_sim_df.index:
        return []

    similar_users = user_sim_df[user_id].sort_values(ascending=False).iloc[1:6]
    recommended_products = set()

    for sim_user in similar_users.index:
        products = user_product_matrix.loc[sim_user].dropna().index
        recommended_products.update(products)

    recommended_df = df[df['product_id'].isin(recommended_products)].drop_duplicates('product_id')
    return recommended_df[['product_id', 'product_name']].values.tolist()

def get_similar_products(product_name, top_n=5):
    product_name = product_name.lower().strip()
    
    if product_name in indices:
        idx = indices[product_name]
    else:
        match = df[df['product_name_clean'].str.contains(product_name[:20])]
        if not match.empty:
            idx = match.index[0]
        else:
            return []

    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)[1:top_n+1]
    product_indices = [i[0] for i in sim_scores]

    # ✅ Drop duplicates by image link to avoid repeated cards
    result_df = df.iloc[product_indices][['product_name', 'discounted_price', 'rating', 'img_link']]
    result_df = result_df.drop_duplicates(subset='img_link')

    return result_df.to_dict('records')

# Export functions
__all__ = ['get_user_recommendations', 'get_product_recommendations', 'get_similar_products']


# In[ ]:




