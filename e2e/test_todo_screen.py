"""要件定義書 第 7 章のシナリオを、やること一覧画面から確かめる E2E テスト。"""

import colorsys
import re
import time
from types import SimpleNamespace

from playwright.sync_api import Browser, Page, Playwright, expect

SAVE_ERROR = "保存できませんでした。もう一度お試しください"
EMPTY_MESSAGE = "やることはありません"


def _rows(page: Page):
    return page.locator("#task-list .task-item")


def _row(page: Page, text: str):
    return _rows(page).filter(has_text=text)


def _expect_open(row) -> None:
    expect(row.get_by_role("checkbox")).to_have_attribute("aria-checked", "false")
    expect(row).not_to_have_class(re.compile(r"\bdone\b"))


def _expect_done(row) -> None:
    expect(row.get_by_role("checkbox")).to_have_attribute("aria-checked", "true")
    expect(row).to_have_class(re.compile(r"\bdone\b"))
    decoration = row.locator(".task-text").evaluate("e => getComputedStyle(e).textDecorationLine")
    assert "line-through" in decoration


def _open_screen(page: Page, url: str) -> None:
    page.goto(url)
    page.wait_for_load_state("networkidle")


def test_add_and_list(page: Page, app_url: str, api: SimpleNamespace) -> None:
    _open_screen(page, app_url)
    input_box = page.locator("#task-input")
    expect(page.get_by_text(EMPTY_MESSAGE)).to_be_visible()

    input_box.fill("牛乳を買う")
    input_box.press("Enter")
    expect(_rows(page)).to_have_count(1)
    expect(input_box).to_have_value("")

    input_box.fill("電気代を払う")
    page.get_by_role("button", name="追加").click()
    expect(_rows(page)).to_have_count(2)
    expect(input_box).to_have_value("")

    input_box.fill("牛乳を買う")
    input_box.press("Enter")
    expect(_rows(page)).to_have_count(3)
    expect(input_box).to_have_value("")

    expect(_rows(page).locator(".task-text")).to_have_text(["牛乳を買う", "電気代を払う", "牛乳を買う"])
    for index in range(3):
        _expect_open(_rows(page).nth(index))
    expect(page.get_by_text(EMPTY_MESSAGE)).to_be_hidden()

    long_text = "".join(str(i % 10) for i in range(101))
    input_box.focus()
    page.keyboard.insert_text(long_text)
    expect(input_box).to_have_value(long_text[:100])


def test_empty_input_rejected(page: Page, app_url: str, api: SimpleNamespace) -> None:
    posts: list[str] = []
    page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and "/api/tasks" in r.url else None)
    _open_screen(page, app_url)
    input_box = page.locator("#task-input")

    input_box.press("Enter")
    page.wait_for_timeout(500)
    expect(_rows(page)).to_have_count(0)
    expect(page.get_by_text(SAVE_ERROR)).to_be_hidden()

    input_box.fill("   ")
    page.get_by_role("button", name="追加").click()
    page.wait_for_timeout(500)
    expect(_rows(page)).to_have_count(0)
    expect(page.get_by_text(SAVE_ERROR)).to_be_hidden()
    assert posts == []

    input_box.fill("  卵を買う  ")
    input_box.press("Enter")
    expect(_rows(page)).to_have_count(1)
    expect(_rows(page).locator(".task-text")).to_have_text(["卵を買う"])
    assert [task["text"] for task in api.list_tasks()] == ["卵を買う"]


def test_toggle_done(page: Page, app_url: str, api: SimpleNamespace) -> None:
    api.create_task("牛乳を買う")
    _open_screen(page, app_url)
    row = _row(page, "牛乳を買う")
    _expect_open(row)

    row.get_by_role("checkbox").click()
    _expect_done(row)
    expect(_rows(page)).to_have_count(1)
    _open_screen(page, app_url)
    _expect_done(_row(page, "牛乳を買う"))

    _row(page, "牛乳を買う").get_by_role("checkbox").click()
    _expect_open(_row(page, "牛乳を買う"))
    _open_screen(page, app_url)
    _expect_open(_row(page, "牛乳を買う"))


def test_delete(page: Page, app_url: str, api: SimpleNamespace) -> None:
    api.create_task("電気代を払う", done=True)
    api.create_task("牛乳を買う")
    dialogs: list[str] = []

    def _on_dialog(dialog) -> None:
        dialogs.append(dialog.message)
        dialog.dismiss()

    page.on("dialog", _on_dialog)
    _open_screen(page, app_url)
    expect(_rows(page)).to_have_count(2)

    _row(page, "電気代を払う").get_by_role("button", name="削除").click()
    expect(_rows(page)).to_have_count(1)
    expect(_rows(page).locator(".task-text")).to_have_text(["牛乳を買う"])

    _row(page, "牛乳を買う").get_by_role("button", name="削除").click()
    expect(_rows(page)).to_have_count(0)
    expect(page.get_by_text(EMPTY_MESSAGE)).to_be_visible()
    assert dialogs == []

    _open_screen(page, app_url)
    expect(page.get_by_text(EMPTY_MESSAGE)).to_be_visible()
    expect(_rows(page)).to_have_count(0)


def _expect_persisted_list(page: Page) -> None:
    expect(_rows(page).locator(".task-text")).to_have_text(["牛乳を買う", "電気代を払う"])
    _expect_open(_rows(page).nth(0))
    _expect_done(_rows(page).nth(1))


def test_persistence(browser: Browser, playwright: Playwright, app_url: str, api: SimpleNamespace) -> None:
    api.create_task("電気代を払う", done=True)
    api.create_task("牛乳を買う")

    first_context = browser.new_context()
    first_page = first_context.new_page()
    _open_screen(first_page, app_url)
    _expect_persisted_list(first_page)
    first_context.close()

    reopened_context = browser.new_context()
    reopened_page = reopened_context.new_page()
    _open_screen(reopened_page, app_url)
    _expect_persisted_list(reopened_page)
    reopened_context.close()

    other_browser = playwright.chromium.launch()
    try:
        other_page = other_browser.new_context().new_page()
        _open_screen(other_page, app_url)
        _expect_persisted_list(other_page)
    finally:
        other_browser.close()


def test_save_failure(page: Page, app_url: str, api: SimpleNamespace) -> None:
    api.create_task("牛乳を買う")
    _open_screen(page, app_url)
    expect(_rows(page)).to_have_count(1)
    page.route("**/api/**", lambda route: route.abort())
    error = page.get_by_text(SAVE_ERROR)
    input_box = page.locator("#task-input")

    def _expect_unchanged() -> None:
        expect(error).to_be_visible()
        expect(_rows(page)).to_have_count(1)
        _expect_open(_row(page, "牛乳を買う"))

    def _reset_error() -> None:
        # 次の操作でも文言が出ることを確かめるため、出ている文言をいったん隠す
        page.evaluate("document.getElementById('save-error').hidden = true")
        expect(error).to_be_hidden()

    input_box.fill("卵を買う")
    input_box.press("Enter")
    _expect_unchanged()
    expect(input_box).to_have_value("卵を買う")

    _reset_error()
    _row(page, "牛乳を買う").get_by_role("checkbox").click()
    _expect_unchanged()

    _reset_error()
    _row(page, "牛乳を買う").get_by_role("button", name="削除").click()
    _expect_unchanged()


def _radius_px(page: Page, selector: str) -> float:
    value = page.locator(selector).first.evaluate("e => getComputedStyle(e).borderTopLeftRadius")
    return float(value.split()[0].replace("px", ""))


def test_look_and_speed(page: Page, app_url: str, api: SimpleNamespace) -> None:
    for index in range(50):
        api.create_task(f"やること {index + 1}")
    _open_screen(page, app_url)
    expect(_rows(page)).to_have_count(50)

    background = page.evaluate("getComputedStyle(document.body).backgroundColor")
    red, green, blue = (int(v) / 255 for v in re.findall(r"\d+", background)[:3])
    _hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
    assert lightness >= 0.9
    assert saturation > 0
    for selector in ["#task-list .task-item", "#add-button", ".delete-button", ".task-check", "#task-input"]:
        assert _radius_px(page, selector) >= 12, selector

    page.evaluate(
        """() => {
            window.__leaveAnimations = [];
            new MutationObserver((records) => {
                for (const record of records) {
                    const el = record.target;
                    if (el.classList && el.classList.contains('task-leave')) {
                        window.__leaveAnimations.push(getComputedStyle(el).animationName);
                    }
                }
            }).observe(document.getElementById('task-list'), {attributes: true, subtree: true, attributeFilter: ['class']});
        }"""
    )

    input_box = page.locator("#task-input")
    input_box.fill("新しいやること")
    started = time.monotonic()
    input_box.press("Enter")
    expect(_rows(page).first.locator(".task-text")).to_have_text("新しいやること")
    assert time.monotonic() - started < 1.0
    assert "fuwa-appear" in _rows(page).first.evaluate("e => getComputedStyle(e).animationName")
    expect(_rows(page)).to_have_count(51)

    target = _row(page, "やること 10")
    started = time.monotonic()
    target.get_by_role("checkbox").click()
    expect(_row(page, "やること 10").get_by_role("checkbox")).to_have_attribute("aria-checked", "true")
    assert time.monotonic() - started < 1.0
    check_animation = _row(page, "やること 10").get_by_role("checkbox").evaluate(
        "e => getComputedStyle(e).animationName"
    )
    assert "check-bounce" in check_animation

    started = time.monotonic()
    _row(page, "やること 20").get_by_role("button", name="削除").click()
    expect(_rows(page)).to_have_count(50)
    assert time.monotonic() - started < 1.0
    assert "fuwa-leave" in page.evaluate("window.__leaveAnimations")
