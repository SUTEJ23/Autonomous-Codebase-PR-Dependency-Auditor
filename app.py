import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
from src.repo_scanner import build_project_graph
from src.ai_auditor import run_ai_audit

st.set_page_config(page_title="Autonomous Codebase & PR Auditor", page_icon="🛡️", layout="wide")

st.title("🛡️ Autonomous Codebase & PR Dependency Auditor")
st.caption("Hybrid Engine: OOPs Multi-Language Parsers + DSA Graph Traversal (BFS/DFS/TopoSort) + LangGraph GenAI")

# Sidebar: Repository Input
with st.sidebar:
    st.header("1. Repository Setup")
    repo_path = st.text_input(
        "Local Path or Public GitHub Repo URL",
        value=".",
        placeholder="e.g. . or https://github.com",
    )
    scan_btn = st.button("Scan & Build Dependency Graph", type="primary", use_container_width=True)

if scan_btn or "graph" in st.session_state:
    if scan_btn:
        try:
            with st.spinner("Cloning/Parsing repository & building Dependency Graph..."):
                st.session_state["graph"] = build_project_graph(repo_path)
        except Exception as e:
            st.error(f"Error scanning repo: {e}")
            st.stop()

    graph = st.session_state["graph"]
    all_files = sorted(graph.nodes.keys())

    if not all_files:
        st.warning("No supported source files (.py, .js, .jsx, .ts, .tsx, .cpp, .h) found in this repository.")
        st.stop()

    # Metrics Row
    cycles = graph.detect_cycles_dfs()
    total_edges = sum(len(v) for v in graph.adj.values())

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Parsed Files (Nodes)", len(all_files))
    m2.metric("Dependency Links (Edges)", total_edges)
    m3.metric("Circular Dependencies (DFS)", len(cycles))

    if cycles:
        with st.expander("⚠️ Circular Dependencies Detected (DFS Cycle Check)", expanded=True):
            for c in cycles:
                st.code(" -> ".join(c))

    st.divider()

    # Left: Graph Visualization | Right: Impact & AI Audit
    col_left, col_right = st.columns([1.15, 1.15])

    with col_left:
        st.subheader("2. Select Modified File & Simulate Change")
        selected_file = st.selectbox("Which file was modified?", all_files)

        # DSA: BFS Blast Radius + Topological Sort
        raw_impacted = graph.get_blast_radius_bfs(selected_file)
        ordered_impacted = graph.topological_order(raw_impacted)

        st.info(
            f"**BFS Blast Radius:** Modifying `{selected_file}` impacts **{len(ordered_impacted)}** "
            f"downstream files ({len(all_files) - 1 - len(ordered_impacted)} unaffected files pruned from LLM context)."
        )

        if ordered_impacted:
            st.write("**Topologically Sorted Impacted Files:**")
            for idx, f in enumerate(ordered_impacted, 1):
                st.markdown(f"`{idx}.` `{f}`")

        # Clean NetworkX Subgraph Visualization
        st.subheader("Live Dependency Graph")
        show_full_repo = st.checkbox("Show all unaffected files in repo", value=False)

        G = nx.DiGraph()
        if show_full_repo:
            visible_files = all_files
        else:
            direct_parents = [u for u, nbrs in graph.adj.items() if selected_file in nbrs]
            visible_files = list(dict.fromkeys([selected_file] + ordered_impacted + direct_parents))

        visible_set = set(visible_files)
        for f in visible_files:
            G.add_node(f)
        for u, neighbors in graph.adj.items():
            if u in visible_set:
                for v in neighbors:
                    if v in visible_set:
                        G.add_edge(u, v)

        fig, ax = plt.subplots(figsize=(9, 6))
        try:
            pos = nx.kamada_kawai_layout(G) if len(G.nodes) > 2 else nx.spring_layout(G, k=1.8, seed=42)
        except Exception:
            pos = nx.spring_layout(G, k=1.8, seed=42)

        node_colors = []
        labels = {}
        for node in G.nodes():
            labels[node] = node.split("/")[-1]
            if node == selected_file:
                node_colors.append("#FF4B4B")   # Red = Modified File
            elif node in ordered_impacted:
                node_colors.append("#FFA500")   # Orange = Impacted (Blast Radius)
            else:
                node_colors.append("#4CAF50")   # Green = Upstream / Safe

        nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=1600, alpha=0.95, ax=ax)
        nx.draw_networkx_edges(
            G, pos, arrows=True, arrowsize=20, edge_color="#555555",
            connectionstyle="arc3,rad=0.08", width=1.5, ax=ax
        )
        nx.draw_networkx_labels(
            G, pos, labels=labels, font_size=9, font_weight="bold",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CCCCCC", alpha=0.92),
            ax=ax
        )
        ax.axis("off")
        plt.tight_layout()
        st.pyplot(fig)
        st.caption("🔴 Modified File  |  🟠 Impacted via BFS  |  🟢 Upstream / Safe")

    with col_right:
        st.subheader("3. Run LangGraph AI Impact Audit")
        change_desc = st.text_area(
            "Describe what you changed in this file:",
            value="Changed function parameters or return structure; check if downstream callers break.",
            height=100,
        )

        if st.button("🚀 Run AI PR Audit", type="primary", use_container_width=True):
            with st.spinner("LangGraph Agent analyzing diff & impacted files..."):
                try:
                    changed_node = graph.nodes[selected_file]
                    impacted_nodes = [graph.nodes[f] for f in ordered_impacted]

                    report = run_ai_audit(
                        changed_file=selected_file,
                        change_description=change_desc,
                        changed_node=changed_node,
                        impacted_nodes=impacted_nodes,
                    )

                    st.metric("AI Risk Score", f"{report.risk_score} / 10")
                    st.markdown(f"**Executive Summary:** {report.summary}")

                    if report.breaking_changes:
                        st.error(f"🚨 {len(report.breaking_changes)} Potential Breaking Changes Found:")
                        for item in report.breaking_changes:
                            with st.expander(f"[{item.severity}] {item.affected_file}", expanded=True):
                                st.write(f"**Reason:** {item.reason}")
                                st.code(item.suggested_fix)
                    else:
                        st.success("✅ No breaking changes detected!")

                    if report.security_warnings:
                        st.warning("🔒 Security Warnings:")
                        for w in report.security_warnings:
                            st.markdown(f"- {w}")

                except Exception as e:
                    st.error(f"AI Audit Failed: {e}")
