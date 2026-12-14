import fastapi
import pytest
from conftest import LUCKY_NUMBER, NAME
from starlette.responses import HTMLResponse
from starlette.testclient import TestClient

from jinja2_fragments import BlockNotFoundError
from jinja2_fragments.fastapi import Jinja2Blocks


@pytest.fixture(scope="session")
def fastapi_app(environment):
    _app = fastapi.FastAPI()

    templates = Jinja2Blocks(env=environment)

    @_app.get("/")
    async def home():
        return {"msg": "Hello World"}

    @_app.get("/simple_page")
    async def simple_page(
        request: fastapi.requests.Request,
        pass_request_via_context: bool = False,
    ):
        """Decorator wraps around route method, but does not define a
        `block_name` paramater, so the template renders normally.
        """
        page_to_render = "simple_page.html.jinja2"
        if pass_request_via_context:
            return templates.TemplateResponse(
                page_to_render, context={"request": request}
            )
        else:
            return templates.TemplateResponse(request, page_to_render)

    @_app.get("/simple_page_content")
    async def simple_page_content(
        request: fastapi.requests.Request,
        pass_request_via_context: bool = False,
    ):
        """Decorator wraps around route method and includes `block_name`
        parameter, so will only render content within that block.
        """
        page_to_render = "simple_page.html.jinja2"
        if pass_request_via_context:
            return templates.TemplateResponse(
                name=page_to_render, context={"request": request}, block_name="content"
            )
        else:
            return templates.TemplateResponse(
                request=request, name=page_to_render, block_name="content"
            )

    @_app.get("/nested_content")
    async def nested_content(request: fastapi.requests.Request):
        """Decorator wraps around route method and includes `block_name`
        plus parameters `name` and `lucky_number` which are passed
        to the template. As a result, `content` will be rendered.
        """
        page_to_render = "nested_blocks_and_variables.html.jinja2"
        return templates.TemplateResponse(
            request,
            page_to_render,
            {"name": NAME, "lucky_number": LUCKY_NUMBER},
            block_name="content",
        )

    @_app.get("/nested_inner")
    async def nested_inner(request: fastapi.requests.Request):
        """Decorator wraps around route method and includes `block_name`
        plus parameters `name` and `lucky_number` which are passed
        to the template. As a result, `inner` will be rendered.
        """
        page_to_render = "nested_blocks_and_variables.html.jinja2"
        return templates.TemplateResponse(
            request,
            page_to_render,
            {"lucky_number": LUCKY_NUMBER},
            block_name="inner",
        )

    @_app.get("/nested_inner_html_response_class", response_class=HTMLResponse)
    async def nested_inner_html_response_class(request: fastapi.requests.Request):
        """Decorator wraps around route method with
        `response_class=HTMLResponse` and includes `block_name`
        plus parameters `name` and `lucky_number` which are passed
        to the template. As a result, `inner` will be rendered.
        """
        page_to_render = "nested_blocks_and_variables.html.jinja2"
        return templates.TemplateResponse(
            request,
            page_to_render,
            {"lucky_number": LUCKY_NUMBER},
            block_name="inner",
        )

    @_app.get("/multiple_blocks")
    async def multiple_blocks(
        request: fastapi.requests.Request,
    ):
        """Decorator wraps around route method and includes `block_names`
        parameter, so it will render content within all given blocks.
        """
        page_to_render = "multiple_blocks.html.jinja2"
        return templates.TemplateResponse(
            request,
            page_to_render,
            {"name": NAME, "lucky_number": LUCKY_NUMBER},
            block_names=["content", "additional_content"],
        )

    @_app.get("/invalid_block")
    async def invalid_block(request: fastapi.requests.Request):
        """Decorator wraps around route method and includes an unexisting block name."""
        return templates.TemplateResponse(
            request,
            "simple_page.html.jinja2",
            block_name="invalid_block",
        )

    @_app.get("/invalid_block_list")
    async def invalid_block_list(request: fastapi.requests.Request):
        """Decorator wraps around route method and includes an unexisting block name
        passed as a list argument."""
        return templates.TemplateResponse(
            request,
            "simple_page.html.jinja2",
            block_names=["invalid_block"],
        )

    return _app


@pytest.fixture(scope="session")
def fastapi_client(fastapi_app):
    _client = TestClient(fastapi_app)
    return _client


class TestFastAPIRenderBlock:
    """Tests each of the methods to make sure the html generated is
    as expected. Removed whitespace and newline characters from html compare
    to make it easier to compare output. I believe either encoding
    or OS makes for odd variances otherwise.
    """

    def test_simple_page(
        self,
        fastapi_client,
        get_html,
    ):
        response = fastapi_client.get("/simple_page")
        html = get_html("simple_page.html")
        assert html == response.text

    def test_simple_page_content(
        self,
        fastapi_client,
        get_html,
    ):
        response = fastapi_client.get("/simple_page_content")
        html = get_html("simple_page_content.html")
        assert html == response.text

    def test_nested_content(
        self,
        fastapi_client,
        get_html,
    ):
        response = fastapi_client.get("/nested_content")
        html = get_html("nested_blocks_and_variables_content.html")
        assert html == response.text

    def test_nested_inner(
        self,
        fastapi_client,
        get_html,
    ):
        response = fastapi_client.get("/nested_inner")
        html = get_html("nested_blocks_and_variables_inner.html")
        assert html == response.text

    def test_multiple_blocks(
        self,
        fastapi_client,
        get_html,
    ):
        response = fastapi_client.get("/multiple_blocks")
        html = get_html("multiple_blocks_all_blocks.html")
        assert html == response.text

    def test_nested_inner_html_response_class(
        self,
        fastapi_client,
        get_html,
    ):
        """using `response_class=HTMLResponse` should still work"""
        response = fastapi_client.get("/nested_inner_html_response_class")
        html = get_html("nested_blocks_and_variables_inner.html")
        assert html == response.text

    def test_exception(self, fastapi_client):
        with pytest.raises(BlockNotFoundError) as exc:
            fastapi_client.get("/invalid_block")

        assert exc.value.block_name == "invalid_block"
        assert exc.value.template_name == "simple_page.html.jinja2"

    def test_exception_block_list(self, fastapi_client):
        with pytest.raises(BlockNotFoundError) as exc:
            fastapi_client.get("/invalid_block_list")

        assert exc.value.block_name == "invalid_block"
        assert exc.value.template_name == "simple_page.html.jinja2"

    def test_deprecation_warning_simple_page(self, fastapi_client, get_html):
        with pytest.warns(DeprecationWarning) as record:
            response = fastapi_client.get(
                "/simple_page", params={"pass_request_via_context": True}
            )

        assert len(record) == 1
        assert "test_fastapi.py" in record[0].filename

        html = get_html("simple_page.html")
        assert html == response.text

    def test_deprecation_warning_simple_page_content(self, fastapi_client, get_html):
        with pytest.warns(DeprecationWarning) as record:
            response = fastapi_client.get(
                "/simple_page_content", params={"pass_request_via_context": True}
            )

        assert len(record) == 1
        assert "test_fastapi.py" in record[0].filename

        html = get_html("simple_page_content.html")
        assert html == response.text
