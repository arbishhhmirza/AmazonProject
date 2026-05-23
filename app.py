#!/usr/bin/env python
# coding: utf-8

# In[6]:


from flask import Flask, request, redirect, session, render_template, url_for
from recommender import get_product_recommendations, get_user_recommendations, get_similar_products

import pandas as pd

app = Flask(__name__)
app.secret_key = 'your-secret-key'  # Needed for session support

# Dummy credentials
USERNAME = "admin"
PASSWORD = "1234"

@app.route('/main')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))  # ✅ redirect if not logged in
    df = pd.read_csv("amazon.csv")
    df = df.dropna(subset=['product_name', 'img_link'])
    df = df[df['img_link'].str.match(r'^https?://.*\.(jpg|jpeg|png)$', na=False)]

    df['rating'] = pd.to_numeric(df['rating'], errors='coerce').fillna(0)
    df['rating_count'] = pd.to_numeric(df['rating_count'], errors='coerce').fillna(0)
    df['discounted_price'] = df['discounted_price'].astype(str).str.replace("₹", "", regex=False).str.replace(",", "")
    df['discounted_price'] = pd.to_numeric(df['discounted_price'], errors='coerce')

    # ✅ Handle search query
    search_query = request.args.get('search')
    if search_query:
        df = df[df['product_name'].str.contains(search_query, case=False, na=False)]

    # Sort and show top
    top_products = df.sort_values(by=['rating', 'rating_count'], ascending=False).head(12)
    recommended_for_you = get_user_recommendations('user_1001', n=6)
    top_products_display = top_products[['product_id', 'product_name', 'discounted_price', 'rating', 'img_link']].to_dict(orient='records')

    return render_template('index.html',products=top_products_display,page_title="Search Results" if search_query else "Top Rated Products",recommendations=recommended_for_you)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    product_id = request.form['product_id']
    df = pd.read_csv("amazon.csv")

    product = df[df['product_id'].astype(str) == str(product_id)].dropna(subset=['product_name', 'img_link'])
    if product.empty:
        return "Product not found", 404

    item = product.iloc[0]
    cart_item = {
        'product_id': item['product_id'],
        'product_name': item['product_name'],
        'price': item['discounted_price'],
        'rating': item['rating'],
        'img_link': item['img_link']
    }

    if 'cart' not in session:
        session['cart'] = []

    session['cart'].append(cart_item)
    session.modified = True  # very important!

    return redirect(url_for('home'))

@app.route('/')
def login_page():
    return render_template('login.html')

# 🔐 Handle login form
@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    if username == USERNAME and password == PASSWORD:
        session['user_id'] = username  # ✅ store session variable
        return redirect(url_for('home'))
    else:
        return "Invalid credentials. Try again."

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_page'))
    
@app.route('/most_bought')
def most_bought():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))  # ✅ redirect if not logged in
    df = pd.read_csv("amazon.csv")
    df = df.dropna(subset=['product_name', 'img_link'])
    df = df[df['img_link'].str.match(r'^https?://.*\.(jpg|jpeg|png)$', na=False)]

    df['rating'] = pd.to_numeric(df['rating'], errors='coerce').fillna(0)
    df['rating_count'] = pd.to_numeric(df['rating_count'], errors='coerce').fillna(0)

    df['discounted_price'] = df['discounted_price'].astype(str).str.replace("₹", "", regex=False).str.replace(",", "")
    df['discounted_price'] = pd.to_numeric(df['discounted_price'], errors='coerce')

    # Sort by how often products were bought (using rating_count)
    top_bought = df.sort_values(by='rating_count', ascending=False).head(12)
    top_bought_display = top_bought[['product_id', 'product_name', 'discounted_price', 'rating', 'img_link']].to_dict(orient='records')

    return render_template('index.html', products=top_bought_display, page_title="Most Bought Products")

@app.route('/recommend', methods=['POST'])
def recommend():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))  # ✅ redirect if not logged in
    product_name = request.form.get('product_name')
    recommendations = get_product_recommendations(product_name)

    if not recommendations:
        message = "Product not found or no recommendations available."
        return render_template('index.html', message=message)

    return render_template('recommendations.html',
                           product_name=product_name,
                           recommendations=recommendations)


# NEW: route for similar product recommendations
@app.route('/recommend_product', methods=['GET'])
def recommend_product():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))  # ✅ redirect if not logged in
    product_name = request.args.get('name')
    recommendations = get_similar_products(product_name)

    return render_template('recommendations.html',
                           product_name=product_name,
                           recommendations=recommendations)

@app.route('/get_cart', methods=['GET'])
def get_cart():
    cart = session.get('cart', [])
    return jsonify(cart)

@app.route('/cart')
def show_cart():
    cart = session.get('cart', [])
    return render_template('cart.html', cart=cart)

@app.route('/clear_cart')
def clear_cart():
    session.pop('cart', None)
    return redirect(url_for('show_cart'))

@app.route('/categories')
def show_all_categories():
    df = pd.read_csv("amazon.csv")
    df = df.dropna(subset=['category'])

    # Normalize categories
    df['category_clean'] = df['category'].str.strip().str.title()

    # Define your main categories
    main_categories = ["Home & Kitchen", "Computers & Accessories", "Electronics"]

    # Replace all other categories with "Other"
    df['category_display'] = df['category_clean'].apply(
        lambda x: x if x in main_categories else 'Other'
    )

    # Get the unique categories to show
    categories = sorted(df['category_display'].unique())

    return render_template('categories.html', categories=categories)

@app.route('/category/<path:category_name>')
def show_category(category_name):
    df = pd.read_csv("amazon.csv")
    df = df.dropna(subset=['product_name', 'img_link', 'category'])

    # Normalize original category field
    df['category_clean'] = df['category'].str.strip().str.replace("&", "and").str.lower()

    # Normalize category_name from URL
    category_name = category_name.strip().lower().replace("-", " ").replace("&", "and")

    # Define your known categories (normalized)
    main_categories = ["computers and accessories", "electronics", "home and kitchen"]

    if category_name == "other":
        filtered = df[~df['category_clean'].isin(main_categories)]
    else:
        filtered = df[df['category_clean'].str.contains(category_name)]

    products = filtered[['product_id', 'product_name', 'discounted_price', 'img_link', 'rating']].dropna()
    product_list = products.to_dict(orient='records')

    return render_template('category_products.html', category=category_name.title(), products=product_list)


if __name__ == '__main__':
    app.run(debug=True)


# In[10]:


import pandas as pd


# In[ ]:




