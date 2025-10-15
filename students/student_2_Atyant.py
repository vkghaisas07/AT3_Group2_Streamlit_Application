import streamlit as st
import requests
import plotly.graph_objects as go
import sys
import os

# Add the parent directory to Python path to enable imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path: 
    sys.path.append(parent_dir)

# Now import from app directory
from app.crypto_data import get_price_history, MAIN_CRYPTOS
from app.st_theme import show_callout

def ethereum_detail_page():
    """Ethereum detailed page with ML prediction"""
    
    if 'selected_crypto' not in st.session_state:
        st.error("No cryptocurrency selected. Please go back to the landing page.")
        if st.button("← Back to Landing Page"):
            st.session_state.page = "landing"
            st.rerun()
        return
    
    crypto = st.session_state.selected_crypto
    
    # Header with back button
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("← Back to Landing"):
            st.session_state.page = "landing"
            st.rerun()
    
    with col2:
        st.markdown(f'<h1 class="main-header">Ξ Ethereum (ETH) - Smart Contract Platform</h1>', 
                   unsafe_allow_html=True)
    
    # Ethereum-specific metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Current Price", 
            f"${crypto.get('current_price', 'N/A'):,.2f}",
            delta=f"{crypto.get('price_change_percentage_24h', 0):.2f}%"
        )
    
    with col2:
        market_cap = crypto.get('market_cap', 0)
        st.metric("Market Cap", f"${market_cap/1e9:.2f}B")
    
    with col3:
        st.metric("Gas Price", "~25 Gwei", help="Current network fee")
    
    with col4:
        st.metric("Total Supply", "120M+ ETH", help="Current circulating supply")
    
    # 🔮 ETHEREUM PREDICTION SECTION
    st.markdown("---")
    st.subheader("🔮 Ethereum AI Price Prediction")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        show_callout("""
        **🤖 AI-Powered ETH Prediction Available!**
        
        Our machine learning model can predict Ethereum's next-day HIGH price using:
        - 📈 Price momentum analysis
        - 📊 Volume patterns  
        - 🔄 Technical indicators
        - 🧠 Advanced feature engineering
        
        **Model Performance:** 99.14% R² Score
        """)
    
    with col2:
        if st.button("🤖 Get ETH Prediction", type="primary", use_container_width=True):
            with st.spinner("🔮 Generating prediction..."):
                try:
                    response = requests.get("http://localhost:8000/predict/ETH", timeout=10)
                    
                    if response.status_code == 200:
                        prediction = response.json()
                        pred_high = prediction.get('pred_high_next', 0)
                        latest_close = prediction.get('latest_close', 0)
                        change_pct = ((pred_high - latest_close) / latest_close * 100)
                        
                        # Display prediction in a nice box
                        st.markdown(f"""
                        <div style="
                            background: linear-gradient(135deg, #4CAF50, #45a049);
                            color: white;
                            padding: 1.5rem;
                            border-radius: 15px;
                            text-align: center;
                            margin: 1rem 0;
                            box-shadow: 0 4px 15px rgba(76, 175, 80, 0.3);
                        ">
                            <h3>🎯 Next-Day HIGH Prediction</h3>
                            <h2>${pred_high:,.2f}</h2>
                            <p>Expected change: {change_pct:+.2f}%</p>
                            <small>Current Close: ${latest_close:,.2f}</small>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Show additional details
                        with st.expander("📊 Prediction Details"):
                            st.json(prediction)
                            
                    else:
                        st.error("❌ Prediction API not available")
                        st.info("💡 **Start the API:** `uvicorn app.main:app --reload --port 8000`")
                        
                except Exception as e:
                    st.error(f"❌ Could not connect to prediction API")
                    st.info("💡 **Make sure your FastAPI server is running on port 8000**")
    
    # Ethereum-specific information
    st.markdown("---")
    st.subheader("Ξ About Ethereum - World Computer")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div style="
            background: rgba(255, 255, 255, 0.9);
            padding: 1.5rem;
            border-radius: 15px;
            margin: 1rem 0;
            box-shadow: 0 8px 25px rgba(0,0,0,0.1);
            backdrop-filter: blur(10px);
            border-left: 4px solid #627EEA;
        ">
            <h4 style="color: #627EEA; margin-bottom: 1rem;">📖 Smart Contract Pioneer</h4>
            <p style="color: #2d3748; line-height: 1.6; font-size: 1rem;">
                Ethereum is a decentralized platform that enables smart contracts and decentralized applications (DApps). 
                Created by Vitalik Buterin in 2015, it's the second-largest cryptocurrency by market cap and the foundation 
                for DeFi, NFTs, and Web3. Ethereum 2.0 transition to Proof-of-Stake has made it more energy efficient.
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        features_html = """
        <li style="color: #4a5568; margin: 0.5rem 0; font-size: 1rem;">🤖 Smart Contracts</li>
        <li style="color: #4a5568; margin: 0.5rem 0; font-size: 1rem;">🏦 DeFi Ecosystem</li>
        <li style="color: #4a5568; margin: 0.5rem 0; font-size: 1rem;">🎨 NFT Marketplace</li>
        <li style="color: #4a5568; margin: 0.5rem 0; font-size: 1rem;">⚡ Proof of Stake</li>
        <li style="color: #4a5568; margin: 0.5rem 0; font-size: 1rem;">🌐 Web3 Foundation</li>
        <li style="color: #4a5568; margin: 0.5rem 0; font-size: 1rem;">🔥 Deflationary (EIP-1559)</li>
        """
        
        st.markdown(f"""
        <div style="
            background: rgba(255, 255, 255, 0.9);
            padding: 1.5rem;
            border-radius: 15px;
            margin: 1rem 0;
            box-shadow: 0 8px 25px rgba(0,0,0,0.1);
            backdrop-filter: blur(10px);
            border-left: 4px solid #627EEA;
        ">
            <h4 style="color: #627EEA; margin-bottom: 1rem;">⭐ Ethereum Features</h4>
            <ul style="list-style: none; padding: 0; margin: 0;">
                {features_html}
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    # Ethereum Network Stats
    st.markdown("---")
    st.subheader("🔗 Ethereum Network Statistics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Block Time", "~12 sec", help="Average time between blocks")
    
    with col2:
        st.metric("Daily Transactions", "1.2M+", help="Network activity")
    
    with col3:
        st.metric("DApps", "3000+", help="Decentralized applications")
    
    with col4:
        st.metric("TVL in DeFi", "$50B+", help="Total Value Locked")
    
    # Price Chart
    st.markdown("---")
    st.subheader("📈 Ethereum Price History")
    
    period = st.selectbox(
        "Select Time Period",
        ["7d", "30d", "90d", "1y"],
        format_func=lambda x: {"7d": "7 Days", "30d": "30 Days", "90d": "90 Days", "1y": "1 Year"}[x]
    )
    
    with st.spinner("Loading Ethereum price history..."):
        price_data = get_price_history("ETH-USD", period)
    
    if price_data is not None and not price_data.empty:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=price_data.index,
            y=price_data['Close'],
            mode='lines',
            name='ETH Price',
            line=dict(color='#627EEA', width=3)
        ))
        
        fig.update_layout(
            title=f"Ethereum Price History ({period})",
            xaxis_title="Date",
            yaxis_title="Price (USD)",
            hovermode='x unified',
            height=500,
            showlegend=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Ethereum Ecosystem
    st.markdown("---")
    st.subheader("🌐 Ethereum Ecosystem")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #627EEA, #4A67D6);
            color: white;
            padding: 1.5rem;
            border-radius: 15px;
            text-align: center;
            margin: 1rem 0;
            box-shadow: 0 4px 15px rgba(98, 126, 234, 0.3);
        ">
            <h4>🏦 DeFi Protocols</h4>
            <p>Uniswap, Aave, Compound, MakerDAO</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #627EEA, #4A67D6);
            color: white;
            padding: 1.5rem;
            border-radius: 15px;
            text-align: center;
            margin: 1rem 0;
            box-shadow: 0 4px 15px rgba(98, 126, 234, 0.3);
        ">
            <h4>🎨 NFT Markets</h4>
            <p>OpenSea, SuperRare, Foundation</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #627EEA, #4A67D6);
            color: white;
            padding: 1.5rem;
            border-radius: 15px;
            text-align: center;
            margin: 1rem 0;
            box-shadow: 0 4px 15px rgba(98, 126, 234, 0.3);
        ">
            <h4>⚡ Layer 2s</h4>
            <p>Polygon, Arbitrum, Optimism</p>
        </div>
        """, unsafe_allow_html=True)