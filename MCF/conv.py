import xml.etree.ElementTree as ET
from xml.dom import minidom
from typing import Any
from math import inf

def export_adterm_to_adtool_xml(root: Any, filename: str = "output_tree.adt") -> str:
    """
    Mengonversi struktur aljabar ADTerm menjadi file XML (.adt) kompatibel ADTool (Kordy).
    """
    adtree_el = ET.Element("adtree")

    def _build_xml_node(term: Any, parent_el: ET.Element):
        # Jika term adalah INH, ADTool meletakkan node Defender (switchRole='yes')
        # sebagai anak langsung dari node Attacker/Subtree yang dilindunginya.
        if term.kind == 'INH':
            target_term = term.children[0]
            defense = term.defender
            target_el = _build_xml_node(target_term, parent_el)

            def_el = ET.SubElement(target_el, "node", refinement="disjunctive", switchRole="yes")
            ET.SubElement(def_el, "label").text = defense.name
            ET.SubElement(def_el, "comment").text = (
                f"INH Defender | beta_D={list(defense.beta_d)}, "
                f"B_d={defense.deploy_cost}, mu={defense.mu}"
            )
            return target_el

        # Penentuan tipe refinement untuk ATT, OR, dan AND
        ref_type = "conjunctive" if term.kind == 'AND' else "disjunctive"
        node_el = ET.SubElement(parent_el, "node", refinement=ref_type)
        ET.SubElement(node_el, "label").text = term.name

        if term.kind == 'ATT':
            u_str = "inf" if term.beta_a[1] == inf else str(term.beta_a[1])
            cvss_str = f", CVSS_E={term.cvss_e}" if term.cvss_e is not None else ""
            ET.SubElement(node_el, "comment").text = (
                f"Attacker Leaf | beta_A=[{term.beta_a[0]}, {u_str}]{cvss_str}"
            )
        else:
            ET.SubElement(node_el, "comment").text = f"{term.kind} Gate"

        for ch in term.children:
            _build_xml_node(ch, node_el)

        return node_el

    _build_xml_node(root, adtree_el)

    # Format XML agar rapi (pretty-printed)
    raw_xml = ET.tostring(adtree_el, encoding="utf-8")
    pretty_xml = minidom.parseString(raw_xml).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")

    with open(filename, "w", encoding="utf-8") as f:
        f.write(pretty_xml)

    print(f"File ADTool XML berhasil disimpan ke: {filename}")
    return pretty_xml