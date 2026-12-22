//! AI Презентации: текст презентации и выделения для помощника и меню «ИИ» (ставится сборкой в
//! crates/engine/src/cmd/page_text.rs, см. studio/build/prepare.py).

use deckcraft_model::{Shape, ShapeKind};
use serde_json::{Value, json};

use super::{CommandSpec, cmd, has_doc};
use crate::{Result, Session};

pub fn specs() -> Vec<CommandSpec> {
    vec![
        cmd!(
            query "text.selection",
            "Selected Text",
            [],
            None,
            "{} → {scope: range|caret|shapes|slide, text, slide, shape?, anchor?, caret?, cell?, notes?, shapes: [{id, name, text}]}: the text an AI action works on — the selected text, else the selected shapes' text, else the current slide's",
            has_doc,
            selection_text
        ),
        cmd!(
            query "document.text",
            "Presentation Text",
            [],
            None,
            "{maxChars?} → {text, slides}: every slide's title, text and speaker notes as plain text (\"Slide N: …\" headings)",
            has_doc,
            presentation_text
        ),
    ]
}

/// The text of `shapes` and their children (groups) and table cells, as `(id, name, text)` for
/// each shape that has any.
fn shape_texts(shapes: &[Shape], out: &mut Vec<(deckcraft_model::ShapeId, String, String)>, depth: usize) {
    if depth > 32 {
        return;
    }
    for sh in shapes {
        match &sh.kind {
            ShapeKind::Group { children, .. } => shape_texts(children, out, depth + 1),
            ShapeKind::Table(t) => {
                let rows: Vec<String> = t.rows.iter().map(|r| r.cells.iter().map(|c| c.text.text().replace('\n', " ")).collect::<Vec<_>>().join(" | ")).collect();
                let text = rows.join("\n");
                if !text.trim().is_empty() {
                    out.push((sh.id, sh.name.clone(), text));
                }
            }
            _ => {
                if let Some(t) = &sh.text {
                    let text = t.text().replace('\u{b}', "\n");
                    if !text.trim().is_empty() {
                        out.push((sh.id, sh.name.clone(), text));
                    }
                }
            }
        }
    }
}

/// The characters of `body` from `a` to `b` (paragraph, char), with `\n` between paragraphs.
fn text_between(body: &deckcraft_model::text::TextBody, a: (usize, usize), b: (usize, usize)) -> String {
    let (a, b) = if a <= b { (a, b) } else { (b, a) };
    let mut out = String::new();
    for (i, p) in body.paragraphs.iter().enumerate().skip(a.0).take(b.0.saturating_sub(a.0) + 1) {
        let text = p.text();
        let from = if i == a.0 { a.1 } else { 0 };
        let to = if i == b.0 { b.1 } else { usize::MAX };
        if i > a.0 {
            out.push('\n');
        }
        out.extend(text.chars().skip(from).take(to.saturating_sub(from)));
    }
    out.replace('\u{b}', "\n")
}

fn selection_text(s: &mut Session, _p: &Value) -> Result<Value> {
    let st = s.doc()?;
    let slide = st.selection.slide;
    if let Some(t) = &st.selection.text {
        let body = super::text::body_of(st, t);
        let text = body.map(|b| text_between(b, t.anchor, t.caret)).unwrap_or_default();
        let whole = body.map(|b| b.text().replace('\u{b}', "\n")).unwrap_or_default();
        let name = if t.notes { String::new() } else { st.shape(t.shape).map(|sh| sh.name.clone()).unwrap_or_default() };
        return Ok(json!({
            "scope": if t.is_range() { "range" } else { "caret" },
            "text": text,
            "slide": slide,
            "shape": if t.notes { Value::Null } else { json!(t.shape) },
            "anchor": [t.anchor.0, t.anchor.1],
            "caret": [t.caret.0, t.caret.1],
            "cell": t.cell.map(|(r, c)| json!([r, c])),
            "notes": t.notes,
            "shapes": [{"id": if t.notes { Value::Null } else { json!(t.shape) }, "name": name, "text": whole}],
        }));
    }
    let mut picked = Vec::new();
    let selected: Vec<Shape> = st.selection.shapes.iter().filter_map(|id| st.shape(*id).cloned()).collect();
    shape_texts(&selected, &mut picked, 0);
    let scope = if picked.is_empty() {
        shape_texts(st.shapes(), &mut picked, 0);
        "slide"
    } else {
        "shapes"
    };
    let text = picked.iter().map(|(_, _, t)| t.as_str()).collect::<Vec<_>>().join("\n\n");
    Ok(json!({
        "scope": scope,
        "text": text,
        "slide": slide,
        "shapes": picked.iter().map(|(id, name, t)| json!({"id": id, "name": name, "text": t})).collect::<Vec<_>>(),
    }))
}

fn presentation_text(s: &mut Session, p: &Value) -> Result<Value> {
    let max = p.get("maxChars").and_then(Value::as_u64).map(|v| v.clamp(1000, 4_000_000) as usize).unwrap_or(2_000_000);
    let st = s.doc()?;
    let mut out = String::new();
    for (i, sl) in st.doc.slides.iter().enumerate() {
        let title = sl.title();
        out.push_str(&format!("Slide {}: {}\n", i + 1, title.trim()));
        let mut texts = Vec::new();
        shape_texts(&sl.shapes, &mut texts, 0);
        for (_, _, t) in texts {
            if t.trim() == title.trim() {
                continue;
            }
            out.push_str(t.trim());
            out.push('\n');
        }
        let notes = sl.notes_text();
        if !notes.trim().is_empty() {
            out.push_str("Notes: ");
            out.push_str(notes.trim());
            out.push('\n');
        }
        out.push('\n');
        if out.len() > max {
            break;
        }
    }
    let text: String = out.chars().take(max).collect();
    Ok(json!({"text": text, "slides": st.doc.slides.len()}))
}
