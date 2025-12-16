# app.py - 完整修复版
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import sys
import os
import logging

# 配置日志 - 完全静默
logging.getLogger('streamlit').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)

# 设置环境变量以禁用某些警告
os.environ['STREAMLIT_SERVER_HEADLESS'] = 'true'

# 页面配置 - 必须放在最前面
st.set_page_config(
    page_title="宏观经济政策模拟沙盘",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# AD-AS 宏观经济模型
class ADASModel:
    def __init__(self, base_params=None):
        """简化的AD-AS宏观经济模型"""
        self.params = base_params or {
            'potential_gdp': 100.0,
            'natural_unemployment': 5.0,
            'inflation_target': 2.0,
            'interest_rate': 3.0,
            'money_supply': 80.0,
            'government_spending': 20.0,
            'tax_rate': 20.0,
            'reserve_ratio': 10.0,
            'mpc': 0.8,
            'investment_sensitivity': 0.3,
            'inflation_expectation': 2.0,
            'output_gap_coefficient': 0.5
        }

    def calculate_gdp(self, params=None):
        """计算GDP"""
        p = {**self.params, **(params or {})}
        consumption = 60 + p['mpc'] * (p['potential_gdp'] * (1 - p['tax_rate'] / 100))
        investment = 20 - 2 * p['interest_rate'] + p['investment_sensitivity'] * p['money_supply']
        government = p['government_spending']
        net_exports = 5 - 0.1 * p['interest_rate']
        gdp = consumption + investment + government + net_exports
        return max(gdp, 0)

    def calculate_inflation(self, params=None):
        """计算通货膨胀率"""
        p = {**self.params, **(params or {})}
        gdp = self.calculate_gdp(params)
        output_gap = (gdp - p['potential_gdp']) / p['potential_gdp'] * 100
        unemployment = max(p['natural_unemployment'] - 0.3 * output_gap, 1)
        inflation = (p['inflation_expectation']
                     + 0.3 * output_gap
                     - 0.5 * (unemployment - p['natural_unemployment']))
        return inflation

    def calculate_unemployment(self, params=None):
        """计算失业率"""
        p = {**self.params, **(params or {})}
        gdp = self.calculate_gdp(params)
        output_gap = (gdp - p['potential_gdp']) / p['potential_gdp'] * 100
        unemployment = max(p['natural_unemployment'] - 0.5 * output_gap, 1)
        return unemployment

    def simulate_policy(self, policy_changes):
        """模拟政策效果"""
        new_params = self.params.copy()

        if 'reserve_ratio_change' in policy_changes:
            rr_change = policy_changes['reserve_ratio_change']
            new_params['reserve_ratio'] = max(1, new_params['reserve_ratio'] + rr_change)
            new_params['money_supply'] *= (1 + rr_change * -0.02)

        if 'fiscal_deficit_change' in policy_changes:
            deficit_change = policy_changes['fiscal_deficit_change']
            new_params['government_spending'] *= (1 + deficit_change / 100)

        if 'tax_rate_change' in policy_changes:
            tax_change = policy_changes['tax_rate_change']
            new_params['tax_rate'] = max(0, min(50, new_params['tax_rate'] + tax_change))

        if 'money_supply_change' in policy_changes:
            ms_change = policy_changes['money_supply_change']
            new_params['money_supply'] *= (1 + ms_change / 100)

        baseline_gdp = self.calculate_gdp()
        new_gdp = self.calculate_gdp(new_params)
        gdp_change = ((new_gdp - baseline_gdp) / baseline_gdp * 100)

        baseline_inflation = self.calculate_inflation()
        new_inflation = self.calculate_inflation(new_params)
        inflation_change = new_inflation - baseline_inflation

        baseline_unemployment = self.calculate_unemployment()
        new_unemployment = self.calculate_unemployment(new_params)
        unemployment_change = new_unemployment - baseline_unemployment

        return {
            'gdp': new_gdp,
            'gdp_change': gdp_change,
            'inflation': new_inflation,
            'inflation_change': inflation_change,
            'unemployment': new_unemployment,
            'unemployment_change': unemployment_change,
            'params': new_params
        }


# 初始化模型
@st.cache_resource
def get_model():
    return ADASModel()


# 主应用
def main():
    model = get_model()

    # 侧边栏
    with st.sidebar:
        st.title("🎮 政策调节面板")
        st.markdown("---")

        st.subheader("🏦 货币政策")
        reserve_ratio_change = st.slider(
            "存款准备金率变化（百分点）",
            -5.0, 5.0, 0.0, 0.1,
            help="降低准备金率 → 增加货币供应 → 刺激经济"
        )

        money_supply_change = st.slider(
            "货币供应量变化（%）",
            -10.0, 10.0, 0.0, 0.5,
            help="直接影响市场流动性"
        )

        st.subheader("💰 财政政策")
        fiscal_deficit_change = st.slider(
            "财政赤字率变化（百分点）",
            -3.0, 3.0, 0.0, 0.1,
            help="增加赤字 → 扩大政府支出 → 刺激需求"
        )

        tax_rate_change = st.slider(
            "税率变化（百分点）",
            -5.0, 5.0, 0.0, 0.1,
            help="降低税率 → 增加居民可支配收入 → 刺激消费"
        )

        st.markdown("---")
        st.subheader("📊 多方案对比")
        compare_mode = st.checkbox("启用多方案对比", value=False)

        scenarios = []
        if compare_mode:
            num_scenarios = st.selectbox("对比方案数量", [2, 3, 4], index=1)

            for i in range(num_scenarios):
                with st.expander(f"方案 {i + 1} 配置", expanded=i == 0):
                    col1, col2 = st.columns(2)
                    with col1:
                        rr = st.slider(f"准备金率", -5.0, 5.0, 0.0, key=f"rr_{i}")
                        ms = st.slider(f"货币供应", -10.0, 10.0, 0.0, key=f"ms_{i}")
                    with col2:
                        fd = st.slider(f"财政赤字", -3.0, 3.0, 0.0, key=f"fd_{i}")
                        tx = st.slider(f"税率", -5.0, 5.0, 0.0, key=f"tx_{i}")

                    scenarios.append({
                        'reserve_ratio_change': rr,
                        'money_supply_change': ms,
                        'fiscal_deficit_change': fd,
                        'tax_rate_change': tx,
                        'name': f"方案{i + 1}"
                    })

    # 主界面
    st.title("📈 宏观经济政策模拟沙盘")
    st.markdown("### AD-AS模型政策效果模拟器")

    # 基础状态显示
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("基础GDP", f"{model.calculate_gdp():.1f}万亿")
    with col2:
        st.metric("基础通胀率", f"{model.calculate_inflation():.1f}%")
    with col3:
        st.metric("基础失业率", f"{model.calculate_unemployment():.1f}%")

    st.markdown("---")

    # 单方案模拟
    if not compare_mode:
        st.subheader("🔍 单政策方案模拟")

        policy_changes = {
            'reserve_ratio_change': reserve_ratio_change,
            'money_supply_change': money_supply_change,
            'fiscal_deficit_change': fiscal_deficit_change,
            'tax_rate_change': tax_rate_change
        }

        result = model.simulate_policy(policy_changes)

        # 显示结果
        col1, col2, col3 = st.columns(3)
        with col1:
            delta = f"{'+' if result['gdp_change'] > 0 else ''}{result['gdp_change']:.2f}%"
            st.metric("预测GDP", f"{result['gdp']:.1f}万亿", delta)
        with col2:
            delta = f"{'+' if result['inflation_change'] > 0 else ''}{result['inflation_change']:.2f}%"
            st.metric("预测通胀率", f"{result['inflation']:.1f}%", delta)
        with col3:
            delta = f"{'-' if result['unemployment_change'] < 0 else '+'}{result['unemployment_change']:.2f}%"
            st.metric("预测失业率", f"{result['unemployment']:.1f}%", delta)

        # 可视化图表
        fig = go.Figure()
        categories = ['GDP变化', '通胀变化', '失业率变化']
        values = [result['gdp_change'], result['inflation_change'],
                  -result['unemployment_change']]

        colors = ['green' if v > 0 else 'red' for v in values]

        fig.add_trace(go.Bar(
            x=categories,
            y=values,
            marker_color=colors,
            text=[f'{v:+.2f}%' for v in values],
            textposition='auto',
        ))

        fig.update_layout(
            title="政策效果对比图",
            yaxis_title="变化百分比 (%)",
            showlegend=False
        )

        # 修复过时的 use_container_width 参数
        st.plotly_chart(fig, use_container_width=True)

    # 多方案对比
    else:
        st.subheader("📊 多方案对比分析")

        if scenarios:
            results = []
            for scenario in scenarios:
                result = model.simulate_policy(scenario)
                result['name'] = scenario['name']
                results.append(result)

            # 对比表格
            comparison_data = []
            for r in results:
                comparison_data.append({
                    '方案': r['name'],
                    'GDP变化(%)': r['gdp_change'],
                    '通胀变化(%)': r['inflation_change'],
                    '失业率变化(%)': r['unemployment_change']
                })

            df_comparison = pd.DataFrame(comparison_data)

            # 样式化表格
            styled_df = df_comparison.style.format({
                'GDP变化(%)': '{:+.2f}%',
                '通胀变化(%)': '{:+.2f}%',
                '失业率变化(%)': '{:+.2f}%'
            }).background_gradient(subset=['GDP变化(%)'], cmap='RdYlGn')

            # 修复过时的 use_container_width 参数
            st.dataframe(styled_df, use_container_width=True)

            # 推荐方案
            best_scenario = max(results, key=lambda x:
            (x['gdp_change'] * 0.4 -
             abs(x['inflation_change']) * 0.3 -
             x['unemployment_change'] * 0.3))

            st.success(f"**推荐方案**: {best_scenario['name']}")

            # 显示详细结果
            with st.expander("查看各方案详情"):
                for r in results:
                    st.write(f"**{r['name']}**:")
                    st.write(f"- GDP变化: {r['gdp_change']:+.2f}%")
                    st.write(f"- 通胀变化: {r['inflation_change']:+.2f}%")
                    st.write(f"- 失业率变化: {r['unemployment_change']:+.2f}%")
                    st.write("---")

    # 帮助信息
    with st.expander("📚 使用说明"):
        st.markdown("""
        ### 使用说明：

        1. **政策调节**：在左侧面板调整货币政策（准备金率、货币供应）和财政政策（赤字率、税率）
        2. **实时预测**：系统即时计算GDP、通胀率、失业率的变化
        3. **多方案对比**：勾选"启用多方案对比"，可同时测试3-4种不同政策组合
        4. **结果解读**：
           - 绿色表示正向影响，红色表示负面影响
           - 系统会推荐综合最优方案

        ### 模型原理：
        - **AD-AS模型**：总需求-总供给模型
        - **货币政策传导**：准备金率→货币乘数→市场流动性→投资消费
        - **财政政策效应**：政府支出乘数、税收乘数
        - **菲利普斯曲线**：通胀与失业的短期权衡

        *注：此为教学简化模型，实际经济更为复杂*
        """)


# 运行应用
if __name__ == "__main__":
    main()