#!/usr/bin/env python3
"""Готовит исходный проект (DeckCraft) к сборке AI Презентации. Запускается перед trunk (packaging/web/package.sh).

Исходный код в репозитории лежит БЕЗ наших правок — ровно как в storytold/deckcraft (ревизия в
studio/UPSTREAM). Всё, чем AI Презентации отличается внутри редактора, — точечные замены ниже; они делаются в
рабочей копии на машине сборки. Обновление на свежий исходный проект: заменить дерево исходников, оставить
studio/, apps/deckcraft-web-boot/ и .github/, запустить сборку. Если исходный проект изменил место,
которое мы правим, сборка остановится здесь и назовёт его.

Переводы интерфейса исходный проект берёт из отдельного хранилища (storytold/craft-i18n, ревизия в
craft-i18n.rev); его копия передаётся переменной CRAFT_I18N_DIR — в ней меняется название программы и
добавляются наши строки перевода (studio/i18n/ru.tsv).

Мост страницы не нужен: свежий исходный проект сам даёт странице window.deckcraft (команды) и режим
«хозяина» (data-host="page" на холсте) — ими пользуется studio.js.

Повторный запуск ничего не портит: сделанная замена распознаётся и пропускается.
"""
import os
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAME = 'AI Презентации'
UPSTREAM_NAME = 'DeckCraft'
# Адрес-метка: по нему страница (studio/web/studio.js) узнаёт «Все приложения» и уходит на homeUrl.
HOME_MARK = 'https://studio.invalid/home'
done = []


def stop(path, what, detail):
    sys.exit(f'prepare.py: {path}: «{what}» — {detail}. Исходный проект изменил это место: поправьте studio/build/prepare.py.')


def edit(path, old, new, what, count=1):
    p = ROOT / path
    s = p.read_text(encoding='utf-8')
    grows = old in new  # замена дописывает к старому тексту: сделана, если новый текст уже есть
    if (new in s) if grows else (old not in s and (not new or new in s)):
        done.append(f'= {what}')
        return
    if s.count(old) != count:
        stop(path, what, f'ожидалось {count} вхождений, найдено {s.count(old)}')
    p.write_text(s.replace(old, new), encoding='utf-8')
    done.append(f'+ {what}')



U = 'crates/ui-egui/src/'

# 1. Русский интерфейс, пока язык не выбран в настройках.
edit(U + 'i18n.rs', 'Lang::from_code(pref).unwrap_or_else(system_lang)', 'Lang::from_code(pref).or_else(|| Lang::from_code("ru")).unwrap_or_else(system_lang)',
     'русский по умолчанию')

# Русского в списке языков исходного проекта ещё нет (перевод в craft-i18n уже есть) — добавляем.
edit(U + 'i18n.rs', 'pub static LANGUAGES: [&str; 4] = ["en", "de", "fr", "es"];', 'pub static LANGUAGES: [&str; 5] = ["en", "de", "fr", "es", "ru"];', 'русский в списке языков')

# 2. Наружу программа не ссылается.
for const, old in [('DISCORD', 'https://discord.gg/artcraft'), ('WEBSITE', 'https://getartcraft.com/'), ('APPS', 'https://getartcraft.com/apps'),
                   ('APP_PAGE', 'https://getartcraft.com/apps/deckcraft'), ('GITHUB', 'https://github.com/storytold/deckcraft'),
                   ('ISSUES', 'https://github.com/storytold/deckcraft/issues')]:
    edit('crates/engine/src/links.rs', f'pub const {const}: &str = "{old}";', f'pub const {const}: &str = "{"https://studio.invalid/bug" if const == "ISSUES" else HOME_MARK}";', f'ссылка {const}')
edit(U + 'dialogs/about.rs', '.community(AboutLink::new(tl!("Join our community on Discord"), links::DISCORD))', '.community(AboutLink::new("Все приложения", links::DISCORD))',
     '«Все приложения» в «О программе»')
edit(U + 'dialogs/about.rs', '.links([AboutLink::new("getartcraft.com/apps/deckcraft", links::APP_PAGE), AboutLink::new(tl!("Source on GitHub"), links::GITHUB)])',
     '.links([AboutLink::new("Основан на DeckCraft (github.com/storytold/deckcraft)", links::GITHUB)])', 'ссылки в «О программе»')

# 3. Значок и название программы (id, имена файлов и ключи настроек не трогаем).
edit(U + 'lib.rs', '../../../assets/app-icon/hicolor/128x128/apps/ai.storyteller.deckcraft.png', '../../../studio/web/apple-touch-icon.png', 'значок программы')
shutil.copyfile(ROOT / 'studio/web/mark.svg', ROOT / 'assets/app-icon/deckcraft-mark.svg')
done.append('+ знак программы (наш studio/web/mark.svg)')
edit(U + 'flavor.rs', 'if is_nightly() { "DeckCraft Nightly" } else { "DeckCraft" }', f'if is_nightly() {{ "DeckCraft Nightly" }} else {{ "{NAME}" }}', 'название: flavor.rs')
edit(U + 'os_window.rs', 'LaunchIdentity::Stable => "DeckCraft",', f'LaunchIdentity::Stable => "{NAME}",', 'название: os_window.rs')
edit(U + 'ribbon/title_bar.rs', '.unwrap_or_else(|| "DeckCraft".into())', f'.unwrap_or_else(|| "{NAME}".into())', 'название: title_bar.rs')

# 4. Новая презентация — «Презентация1», шрифт — Arial (Inter у получателя нет, PowerPoint подменял бы его), язык текста — русский.
edit('crates/engine/src/lib.rs', 'format!("Presentation{}", self.untitled)', 'format!("Презентация{}", self.untitled)', 'имя новой презентации')
edit('crates/model/src/theme.rs', '            "Inter",\n            "Inter",\n', '            "Arial",\n            "Arial",\n', 'шрифт тем — Arial', 2)
edit('crates/model/src/theme.rs', '        f("Inter", "Inter", "Inter"),\n', '        f("Arial", "Arial", "Arial"),\n        f("Calibri", "Calibri", "Calibri"),\n        f("Times New Roman", "Times New Roman", "Times New Roman"),\n        f("PT Sans", "PT Sans", "PT Sans"),\n        f("Inter", "Inter", "Inter"),\n', 'наборы шрифтов')
edit('crates/engine/src/cmd/review.rs', 'found.unwrap_or_else(|| "en-US".into())', 'found.unwrap_or_else(|| "ru-RU".into())', 'язык проверки — русский')
edit(U + 'dialogs/language.rs', 'props.lang.unwrap_or_else(|| "en-US".into())', 'props.lang.unwrap_or_else(|| "ru-RU".into())', 'язык текста — русский')

# Галереи и списки, где исходный проект показывает английские названия как есть: анимация, переходы, темы, звуки.
B = 'crates/ui-egui/src/ribbon/'
T = 'crate::i18n::t({}).to_string()'
edit(B + 'animations.rs', 'label: a.1.into(), face', 'label: crate::i18n::t(a.1).to_string().into(), face', 'названия анимации в ленте')
edit(B + 'animations.rs', 'Tile::new(a.1).thumb', 'Tile::new(crate::i18n::t(a.1).to_string()).thumb', 'названия анимации в галерее')
edit(B + 'animations.rs', "MenuItem::new(a.1.replace('&', \"&&\"))", "MenuItem::new(crate::i18n::t(a.1).replace('&', \"&&\"))", 'названия анимации в меню')
edit(B + 'animations.rs', 'MenuItem::new(animation_option_label(effect, option))', 'MenuItem::new(crate::i18n::t(&animation_option_label(effect, option)).to_string())', 'параметры анимации')
edit(B + 'transitions.rs', 'label: x.1.into(), face', 'label: crate::i18n::t(x.1).to_string().into(), face', 'названия переходов в ленте')
edit(B + 'transitions.rs', 'Tile::new(x.1).thumb', 'Tile::new(crate::i18n::t(x.1).to_string()).thumb', 'названия переходов в галерее')
edit(B + 'transitions.rs', 'MenuItem::new(deckcraft_model::anim::transition_option_label(&kind, option))', 'MenuItem::new(crate::i18n::t(&deckcraft_model::anim::transition_option_label(&kind, option)).to_string())', 'параметры переходов')
edit(B + 'transitions.rs', 'Entry::new(SoundChoice::Builtin(id), label)', 'Entry::new(SoundChoice::Builtin(id), crate::i18n::t(label).to_string())', 'звуки переходов')
edit(B + 'transitions.rs', 'if stop { "[Stop Previous Sound]".into() } else { "[No Sound]".into() }', 'if stop { crate::i18n::t("[Stop Previous Sound]").to_string() } else { crate::i18n::t("[No Sound]").to_string() }', 'без звука')
edit(B + 'design.rs', 'label: name.clone().into(), face', 'label: crate::i18n::t(name).to_string().into(), face', 'названия тем в ленте')
edit(B + 'design.rs', 'Tile::new(names[i].clone()).thumb', 'Tile::new(crate::i18n::t(&names[i]).to_string()).thumb', 'названия тем в галерее')
edit(B + 'design.rs', 'label: th.colors.name.clone().into(), face', 'label: crate::i18n::t(&th.colors.name).to_string().into(), face', 'названия вариантов')
edit(B + 'design.rs', 'MenuItem::new(cs.name.clone())', 'MenuItem::new(crate::i18n::t(&cs.name).to_string())', 'названия цветов')
edit(B + 'design.rs', 'MenuItem::new(fs.name.clone()).show', 'MenuItem::new(crate::i18n::t(&fs.name).to_string()).show', 'названия эффектов')
edit('crates/ui-egui/src/ribbon/title_bar.rs', 'Title::unsaved(text).mark(UnsavedMark::Edited)', 'Title::new(format!("{text} — изменено"))', 'пометка «изменено»')
edit('crates/ui-egui/src/ribbon/title_bar.rs', 'use craft::ui::shell::{Title, TitleBar, UnsavedMark};', 'use craft::ui::shell::{Title, TitleBar};', 'пометка «изменено»: импорт')
# Ctrl+S новой презентации — в PPTX (его открывают и другие программы), а не в собственном формате редактора.
# Текст презентации и выделения для помощника и меню «ИИ», «Скачать PDF» в списке быстрых задач.
shutil.copyfile(ROOT / 'studio/bridge/page_text.rs', ROOT / 'crates/engine/src/cmd/page_text.rs')
edit('crates/engine/src/cmd.rs', 'pub mod inspect;\n', 'pub mod inspect;\nmod page_text;\n', 'текст презентации для помощника: модуль')
edit('crates/engine/src/cmd.rs', '        v.extend(inspect::specs());\n', '        v.extend(inspect::specs());\n        v.extend(page_text::specs());\n', 'текст презентации для помощника: команды')
edit('crates/ui-egui/src/app/catalog.rs', '    UiCommand { id: "app.exportDialog", label: "Export…", params: "{}" },\n',
     '    UiCommand { id: "app.exportDialog", label: "Export…", params: "{}" },\n    UiCommand { id: "app.exportAs", label: "Export As", params: "{format: pdf|png|pngAll|jpeg|pptx|outline|rtf|gif}" },\n', '«Скачать PDF»: команда')
edit('crates/ui-egui/src/app/commands.rs', '            "app.exportDialog" => self.open_dialog("export", p.clone()),\n',
     '            "app.exportDialog" => self.open_dialog("export", p.clone()),\n'
     '            "app.exportAs" => {\n'
     '                let format = p.get("format").and_then(Value::as_str).ok_or("missing `format`")?.to_string();\n'
     '                if self.session.active().is_none() {\n'
     '                    return Err("no presentation open".into());\n'
     '                }\n'
     '                if !self.export_as(&format, p.clone()) {\n'
     '                    return Err("не удалось сохранить файл".into());\n'
     '                }\n'
     '            }\n', '«Скачать PDF»: действие')
# Имя, под которым страница сохранила презентацию на сервере, становится именем открытого документа.
edit('crates/engine/src/cmd/file.rs', '        cmd!(noundo "file.openBytes", "Open Data", [], None, "{name, data: base64}", always, open_bytes),\n',
     '        cmd!(noundo "file.openBytes", "Open Data", [], None, "{name, data: base64}", always, open_bytes),\n'
     '        cmd!(noundo "file.setTitle", "Rename Presentation", [], None, "{name}", has_doc, set_title),\n', 'имя после сохранения: команда')
edit('crates/engine/src/cmd/file.rs', 'fn open_bytes(s: &mut Session, p: &Value) -> Result<Value> {\n',
     '/// AI Презентации: страница сохранила файл под этим именем.\n'
     'fn set_title(s: &mut Session, p: &Value) -> Result<Value> {\n'
     '    let name = str_param(p, "name").ok_or_else(|| bad("file.setTitle", "missing `name`"))?.to_string();\n'
     '    let st = s.doc_mut()?;\n'
     '    if let Some(path) = st.path.as_deref() {\n'
     '        let file = std::path::Path::new(path);\n'
     '        let ext = file.extension().and_then(|e| e.to_str()).unwrap_or("pptx");\n'
     '        st.path = Some(file.with_file_name(format!("{name}.{ext}")).to_string_lossy().into_owned());\n'
     '    }\n'
     '    st.title.clone_from(&name);\n'
     '    Ok(json!({ "title": name }))\n'
     '}\n\n'
     'fn open_bytes(s: &mut Session, p: &Value) -> Result<Value> {\n', 'имя после сохранения: действие')
edit('crates/ui-egui/src/app/files.rs', '        return (format!("{}.deckcraft", doc.title()), "deckcraft", None);', '        return (format!("{}.pptx", doc.title()), "pptx", None);', 'сохранение по умолчанию — PPTX')
edit('crates/ui-egui/src/app/files.rs', '                        self.save_as_dialog("deckcraft");', '                        self.save_as_dialog("pptx");', '«Сохранить как» — PPTX')
edit('crates/ui-egui/src/app/commands.rs', '"app.saveAsDialog" => self.save_as_dialog("deckcraft"),', '"app.saveAsDialog" => self.save_as_dialog("pptx"),', '«Сохранить как» из меню — PPTX')
# В списке шрифтов сверху — привычные имена: рисуются открытыми шрифтами той же ширины (Liberation, Carlito, Caladea).
edit(B + 'fonts.rs', '''    [(&master.theme.fonts.major.latin, "Headings"), (&master.theme.fonts.minor.latin, "Body")]
        .into_iter()
        .map(|(family, role)| HostFontRow::face(family.clone(), format!("{family} ({role})"), None))
        .collect()
''', '''    let mut rows: Vec<HostFontRow> = [(&master.theme.fonts.major.latin, "заголовки"), (&master.theme.fonts.minor.latin, "основной текст")]
        .into_iter()
        .map(|(family, role)| HostFontRow::face(family.clone(), format!("{family} ({role})"), None))
        .collect();
    let used = [master.theme.fonts.major.latin.as_str(), master.theme.fonts.minor.latin.as_str()];
    for family in ["Arial", "Times New Roman", "Calibri", "Courier New"] {
        if !used.contains(&family) {
            rows.push(HostFontRow::face(family.to_string(), family.to_string(), None));
        }
    }
    rows
''', 'привычные шрифты в списке')

# 6. Переводы: название программы и наши строки, которых нет в общем каталоге.
i18n = os.environ.get('CRAFT_I18N_DIR', '')
cat = pathlib.Path(i18n) / 'locales/ru/deckcraft.tsv' if i18n else None
if not cat or not cat.is_file():
    sys.exit('prepare.py: CRAFT_I18N_DIR не задан или в нём нет locales/ru/deckcraft.tsv — без него интерфейс был бы английским.')


def rows(text):
    for line in text.split('\n'):
        if line.startswith('#') or '\t' not in line:
            continue
        cols = line.split('\t')
        if len(cols) == 2:  # наш каталог прошлых выпусков: English <TAB> Русский
            cols = [''] + cols
        yield cols[0], cols[1], '\t'.join(cols[2:])


changed = added = 0
for f in (cat, cat.with_name('common.tsv')):
    if not f.is_file():
        continue
    lines = f.read_text(encoding='utf-8').split('\n')
    for i, line in enumerate(lines):
        if line.startswith('#') or line.count('\t') < 2:
            continue
        ctx, src, tr = line.split('\t', 2)
        if 'Discord' in src and ctx == '':
            # Ссылка на сообщество исходного проекта у нас ведёт на главную страницу со всеми приложениями.
            tr = 'Все\\nприложения' if '\\n' in src else 'Все приложения'
            lines[i] = '\t'.join([ctx, src, tr])
            changed += 1
        elif UPSTREAM_NAME in tr:
            lines[i] = '\t'.join([ctx, src, tr.replace(UPSTREAM_NAME, NAME)])
            changed += 1
    if f == cat:
        have = {(c, s) for c, s, _ in rows('\n'.join(lines))}
        common = cat.with_name('common.tsv')
        if common.is_file():
            have |= {(c, s) for c, s, _ in rows(common.read_text(encoding='utf-8'))}
        extra = [(c, s, t.replace(UPSTREAM_NAME, NAME)) for c, s, t in rows((ROOT / 'studio/i18n/ru-extra.tsv').read_text(encoding='utf-8'))
                 if t and (c, s) not in have]
        extra += [e for e in [('', UPSTREAM_NAME, NAME)] if (e[0], e[1]) not in have and e[:2] not in {x[:2] for x in extra}]
        if extra:
            while lines and lines[-1] == '':
                lines.pop()
            lines += ['\t'.join(e) for e in extra] + ['']
            added = len(extra)
    f.write_text('\n'.join(lines), encoding='utf-8')
done.append(f'+ переводы: название в {changed} строках, добавлено наших строк: {added}')

# === Фирменная тема внутри редактора ===

# Фирменная тема внутри редактора (studio/bridge/dwr_theme.rs, один на все наши программы): тёмная тема получает
# графитовые поверхности и приглушённый фиолетовый акцент, пока на странице выбрана «Фирменная».
U = 'crates/ui-egui/src/'
shutil.copyfile(ROOT / 'studio/bridge/dwr_theme.rs', ROOT / U / 'dwr_theme.rs')
edit(U + 'lib.rs', 'pub mod theme;\n', 'pub mod theme;\npub mod dwr_theme;\n', 'фирменная тема: модуль')
PAGE_BRAND = 'eframe::web_sys::window().and_then(|w| w.document()).and_then(|d| d.document_element()).is_some_and(|e| e.class_name().split_whitespace().any(|c| c == "studio-brand"))'


def brand_tokens(path, keep=(), **kinds):
    """Метод Tokens::brand(): каждое поле-цвет перекрашивается само (auto), кроме перечисленных."""
    s = (ROOT / path).read_text(encoding='utf-8')
    body = s.split('pub struct Tokens {', 1)[1].split('\n}', 1)[0]
    fields = [l.split(':')[0].replace('pub', '').strip() for l in body.splitlines() if l.strip().startswith('pub ') and l.strip().endswith(': Color32,')]
    how = {f: k for k, fs in kinds.items() for f in fs}
    lost = [f for f in list(how) + list(keep) if f not in fields]
    if lost or len(fields) < 15:
        stop(path, 'фирменная тема: цвета', f'нет полей: {lost}, всего {len(fields)}')
    fixed = {'solid': 'crate::dwr_theme::VIOLET', 'hover': 'crate::dwr_theme::VIOLET_HOVER', 'white': 'Color32::WHITE', 'ink': 'Color32::from_rgb(0x16, 0x12, 0x28)'}
    rows = ''.join(f'            {f}: ' + (fixed.get(how.get(f)) or f'crate::dwr_theme::{how.get(f, "auto")}(self.{f})') + ',\n' for f in fields if f not in keep)
    (ROOT / path).write_text(s + f"""
impl Tokens {{
    /// Эти же цвета в фирменной теме (crate::dwr_theme).
    pub(crate) fn brand(self) -> Self {{
        Tokens {{
{rows}            ..self
        }}
    }}
}}
""", encoding='utf-8')
    done.append(f'+ фирменная тема: {len(fields)} цветов')


brand_tokens(U + 'theme.rs', keep=('border', 'handle_fill', 'handle_stroke', 'guide', 'caret', 'text_selection', 'shadow'), solid=('accent',), white=('accent_text',), hover=('selection',), vivid=('contextual',), soft=('selected',))
edit(U + 'theme.rs', '    pub fn dark() -> Self {\n', """    pub fn dark() -> Self {
        // Фирменная тема (crate::dwr_theme); посчитана один раз.
        static BRAND_TOKENS: std::sync::LazyLock<Tokens> = std::sync::LazyLock::new(|| Tokens::plain_dark().brand());
        if crate::dwr_theme::on() { *BRAND_TOKENS } else { Tokens::plain_dark() }
    }
    fn plain_dark() -> Self {
""", 'фирменная тема: тёмная палитра')
edit(U + 'app.rs', '            root.values.set(craft::ui::primitives::FlagMark::Wave);\n', """            if crate::dwr_theme::on()
                && let Some(def) = crate::dwr_theme::theme(craft::theme::ThemeId::suite_default().as_str())
            {
                root = root.library_theme(def);
            }
            root.values.set(craft::ui::primitives::FlagMark::Wave);
""", 'фирменная тема: корень')
edit('apps/deckcraft-web/src/web.rs', '        self.app.raw_input_hook(ctx, raw);\n', '        if deckcraft_ui_egui::dwr_theme::set(' + PAGE_BRAND + ') {\n            ctx.request_repaint();\n        }\n        self.app.raw_input_hook(ctx, raw);\n', 'фирменная тема: со страницы')

print('prepare.py:', NAME)
for d in done:
    print('  ', d)
