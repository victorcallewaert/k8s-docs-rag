from k8s_docs_rag.corpus import clean, parse_page


def test_glossary_tooltip_keeps_its_text() -> None:
    assert clean('A {{< glossary_tooltip text="Pod" term_id="pod" >}} runs.') == "A Pod runs."


def test_glossary_tooltip_without_text_keeps_its_term_id() -> None:
    assert clean('{{< glossary_tooltip term_id="kubelet" >}} starts it.') == "kubelet starts it."


def test_other_shortcodes_and_comments_are_removed() -> None:
    raw = "{{< note >}}\nKeep this.\n{{< /note >}}\n<!-- hidden -->"

    assert clean(raw) == "Keep this."


def test_front_matter_gives_the_title_and_is_stripped() -> None:
    raw = '---\ntitle: "Pods"\nweight: 10\n---\nPods are the smallest unit.\n'

    page = parse_page(raw, "workloads/pods/_index.md")

    assert page.title == "Pods"
    assert page.text == "Pods are the smallest unit."


def test_heading_anchor_ids_are_removed() -> None:
    raw = "## Image pull Secrets {#using-imagepullsecrets}\nBody."

    assert clean(raw) == "## Image pull Secrets\nBody."
