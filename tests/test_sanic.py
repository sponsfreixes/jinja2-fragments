import pytest
import sanic
import sanic_ext
from conftest import LUCKY_NUMBER, NAME
from sanic_testing.testing import SanicTestClient

from jinja2_fragments.sanic import render as sanic_render


@pytest.fixture(scope="session")
def sanic_app():
    app = sanic.Sanic(__name__)
    app.extend(config=sanic_ext.Config(templating_path_to_templates="tests/templates"))
    app.ext.environment.lstrip_blocks = True
    app.ext.environment.trim_blocks = True

    @app.get("/simple_page")
    async def simple_page(request: sanic.Request):
        template = "simple_page.html.jinja2"
        block = (
            "content" if request.args.get("only_content").lower() == "true" else None
        )
        return await sanic_render(template, block=block)

    @app.get("/nested_content")
    async def nested_content(request: sanic.Request):
        return await sanic_render(
            "nested_blocks_and_variables.html.jinja2",
            block="content",
            context={"name": NAME, "lucky_number": LUCKY_NUMBER},
        )

    @app.get("/nested_inner")
    async def nested_inner(request: sanic.Request):
        return await sanic_render(
            "nested_blocks_and_variables.html.jinja2",
            block="inner",
            context={"lucky_number": LUCKY_NUMBER},
        )

    @app.get("/multiple_blocks")
    async def multiple_blocks(request: sanic.Request):
        return await sanic_render(
            "multiple_blocks.html.jinja2",
            blocks=["content", "additional_content"],
            context={"name": NAME, "lucky_number": LUCKY_NUMBER},
        )

    yield app


@pytest.fixture(scope="session")
def sanic_client(sanic_app: sanic.Sanic):
    return sanic_app.test_client


class TestSanicRenderBlock:
    @pytest.mark.parametrize(
        "only_content, html_name",
        [
            (False, "simple_page.html"),
            (True, "simple_page_content.html"),
        ],
    )
    def test_simple_page(
        self, sanic_client: "SanicTestClient", get_html, only_content, html_name
    ):
        _, response = sanic_client.get(
            "/simple_page", params={"only_content": only_content}
        )
        html = get_html(html_name)
        assert html == response.text

    @pytest.mark.parametrize(
        "route, html_name",
        [
            ("/nested_content", "nested_blocks_and_variables_content.html"),
            ("/nested_inner", "nested_blocks_and_variables_inner.html"),
        ],
    )
    def test_nested_page(self, sanic_client, get_html, route, html_name):
        _, response = sanic_client.get(route)
        html = get_html(html_name)
        assert html == response.text

    @pytest.mark.parametrize(
        "route, html_name",
        [
            ("/multiple_blocks", "multiple_blocks_all_blocks.html"),
        ],
    )
    def test_multiple_blocks(self, sanic_client, get_html, route, html_name):
        _, response = sanic_client.get(route)
        html = get_html(html_name)
        assert html == response.text
