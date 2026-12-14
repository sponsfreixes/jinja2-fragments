import pytest
import quart

from jinja2_fragments import BlockNotFoundError
from jinja2_fragments.quart import render_block, render_blocks


class TestQuartRenderBlock:
    @pytest.mark.parametrize(
        "only_content, html_name",
        [
            (False, "simple_page.html"),
            (True, "simple_page_content.html"),
        ],
    )
    @pytest.mark.asyncio
    async def test_simple_page(self, quart_client, get_html, only_content, html_name):
        response = await quart_client.get(
            "/simple_page", query_string={"only_content": only_content}
        )
        response_text = await response.get_data(True)

        html = get_html(html_name)
        assert html == response_text

    @pytest.mark.parametrize(
        "route, html_name",
        [
            ("/nested_content", "nested_blocks_and_variables_content.html"),
            ("/nested_inner", "nested_blocks_and_variables_inner.html"),
        ],
    )
    @pytest.mark.asyncio
    async def test_nested_page(self, quart_client, get_html, route, html_name):
        response = await quart_client.get(route)
        response_text = await response.get_data(True)

        html = get_html(html_name)
        assert html == response_text

    @pytest.mark.asyncio
    async def test_exception(self, quart_app):
        with pytest.raises(BlockNotFoundError) as exc:
            async with quart_app.app_context():
                await render_block("simple_page.html.jinja2", "invalid_block")

        assert exc.value.block_name == "invalid_block"
        assert exc.value.template_name == "simple_page.html.jinja2"

    @pytest.mark.asyncio
    async def test_context_processor(self, get_html):
        app = quart.Quart(__name__)
        app.config["TESTING"] = True
        app.jinja_env.lstrip_blocks = True
        app.jinja_env.trim_blocks = True

        @app.context_processor
        def inject_template_vars():
            return {"name": "Guido", "lucky_number": "42"}

        @app.get("/single_block")
        async def single_block():
            return await render_block(
                "nested_blocks_and_variables.html.jinja2", "content"
            )

        @app.get("/multi_blocks")
        async def multi_blocks():
            return await render_blocks(
                "multiple_blocks.html.jinja2", ["content", "additional_content"]
            )

        client = app.test_client()

        single_response = await client.get("/single_block")
        assert await single_response.get_data(True) == get_html(
            "nested_blocks_and_variables_content.html"
        )

        multi_response = await client.get("/multi_blocks")
        assert await multi_response.get_data(True) == get_html(
            "multiple_blocks_all_blocks.html"
        )


class TestQuartRenderBlocks:
    @pytest.mark.asyncio
    async def test_multiple_blocks(self, quart_client, get_html):
        response = await quart_client.get("/multiple_blocks")
        response_text = await response.get_data(True)

        html = get_html("multiple_blocks_all_blocks.html")
        assert html == response_text
