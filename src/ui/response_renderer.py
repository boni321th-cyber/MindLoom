"""Streamlit renderer for validated general-purpose MindLoom responses."""
from __future__ import annotations


def render_response(st, response: dict) -> None:
    if not isinstance(response, dict) or not response.get("ok"):
        st.error((response or {}).get("error", "উত্তরটি প্রদর্শন করা যায়নি।"))
        return
    st.subheader(response.get("title", "MindLoom উত্তর"))
    for block in response.get("blocks", []):
        kind = block["type"]
        if kind == "heading":
            st.markdown("### " + block["content"])
        elif kind == "math":
            st.latex(block["content"])
        elif kind == "table":
            st.table({"": []} if not block["rows"] else [
                dict(zip(block["headers"], row)) for row in block["rows"]
            ])
        elif kind == "code":
            st.code(block["content"], language=block.get("language", "text"))
        elif kind == "bullet_list":
            for item in block["items"]:
                st.markdown("- " + item)
        elif kind == "numbered_list":
            for index, item in enumerate(block["items"], 1):
                st.markdown(f"{index}. {item}")
        elif kind == "warning":
            st.warning(block["content"])
        else:
            st.markdown(block["content"])
    st.caption(response.get("verification", "AI-generated response."))
