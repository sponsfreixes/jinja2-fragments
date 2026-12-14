import warnings
from pathlib import Path

import litestar
import pytest
from conftest import LUCKY_NUMBER, NAME
from jinja2 import Environment, FileSystemLoader, select_autoescape
from litestar.contrib.jinja import JinjaTemplateEngine
from litestar.response import Response, Template
from litestar.template.config import TemplateConfig
from litestar.testing import TestClient as LitestarTestClient

try:
    # litestar>=2.13.0
    from litestar.plugins.htmx import HTMXRequest
except ImportError:
    # litestar<2.13.0
    from litestar.contrib.htmx.request import HTMXRequest

from jinja2_fragments.litestar import BlockNotFoundError, HTMXBlockTemplate


@pytest.fixture(scope="session")
def litestar_app():
    jinja_env = Environment(
        loader=FileSystemLoader("tests/templates"),
        autoescape=select_autoescape(("html", "jinja2")),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    template_config = TemplateConfig(
        directory=Path("tests/templates"),
        engine=JinjaTemplateEngine.from_environment(jinja_env),
    )

    def notfound_handler(
        request: HTMXRequest, exception: BlockNotFoundError
    ) -> Response:
        return Response(
            {
                "detail": f"Validation failed for {request.method}",
                "extra": exception.detail,
            },
            status_code=401,
        )

    @litestar.get(path="/", sync_to_thread=False)
    def get_form(request: HTMXRequest) -> Template:
        context = {"magic_number": 45, "name": "Bob"}
        htmx = request.htmx
        if htmx:
            context = {"magic_number": 42, "name": "Bob"}
            print(htmx.current_url)
            print("we are here")
            return HTMXBlockTemplate(
                template_name="simple_page.html.jinja2",
                context=context,
                block_name="content",
            )
        else:
            return HTMXBlockTemplate(
                template_name="simple_page.html.jinja2", context=context
            )

    @litestar.get(path="/simple_page", sync_to_thread=False)
    def simple_page(request: HTMXRequest) -> Template:
        template = "simple_page.html.jinja2"
        if (
            request.query_params.get("only_content")
            and request.query_params["only_content"].lower() != "false"
        ):
            return HTMXBlockTemplate(template_name=template, block_name="content")
        else:
            return HTMXBlockTemplate(
                template_name=template,
                context={"name": NAME, "lucky_number": LUCKY_NUMBER},
            )

    @litestar.get(path="/nested_content", sync_to_thread=False)
    def nested_content(request: HTMXRequest) -> Template:
        return HTMXBlockTemplate(
            template_name="nested_blocks_and_variables.html.jinja2",
            context={"name": NAME, "lucky_number": LUCKY_NUMBER},
            block_name="content",
        )

    @litestar.get(path="/nested_inner", sync_to_thread=False)
    def nested_inner(request: HTMXRequest) -> Template:
        return HTMXBlockTemplate(
            template_name="nested_blocks_and_variables.html.jinja2",
            context={"lucky_number": LUCKY_NUMBER},
            block_name="inner",
        )

    @litestar.get(path="/invalid_block", sync_to_thread=False)
    def invalid_block(request: HTMXRequest) -> Template:
        return HTMXBlockTemplate(
            template_name="simple_page.html.jinja2",
            context={"name": NAME, "lucky_number": LUCKY_NUMBER},
            block_name="invalid_block",
        )

    @litestar.get(path="/multiple_blocks", sync_to_thread=False)
    def multiple_blocks(request: HTMXRequest) -> Template:
        return HTMXBlockTemplate(
            template_name="multiple_blocks.html.jinja2",
            context={"name": NAME, "lucky_number": LUCKY_NUMBER},
            block_names=["content", "additional_content"],
        )

    app = litestar.Litestar(
        route_handlers=[
            get_form,
            simple_page,
            nested_content,
            nested_inner,
            invalid_block,
            multiple_blocks,
        ],
        debug=True,
        request_class=HTMXRequest,
        template_config=template_config,
        exception_handlers={BlockNotFoundError: notfound_handler},
    )

    yield app


@pytest.fixture(scope="session")
def litestar_client(litestar_app):
    client = LitestarTestClient(app=litestar_app)
    return client


class TestLitestarRenderBlock:
    def test_app(self, litestar_client):
        response = litestar_client.get("/")
        assert response.status_code == 200

    @pytest.mark.parametrize(
        "only_content, html_name",
        [
            (False, "simple_page.html"),
            (True, "simple_page_content.html"),
        ],
    )
    def test_simple_page(self, litestar_client, get_html, only_content, html_name):
        response = litestar_client.get(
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
    def test_nested_page(self, litestar_client, get_html, route, html_name):
        response = litestar_client.get(route)

        html = get_html(html_name)
        assert html == response.text

    def test_exception(self, litestar_client):
        response = litestar_client.get("/invalid_block")
        msg = (response.content).decode("utf-8")

        assert response.status_code == 401
        assert (
            msg
            == '{"detail":"Validation failed for GET","extra":\
"Block \'invalid_block\' not found in template \'simple_page.html.jinja2\'"}'
        )

    @pytest.mark.parametrize(
        "route, html_name",
        [
            ("/multiple_blocks", "multiple_blocks_all_blocks.html"),
        ],
    )
    def test_multiple_blocks(self, litestar_client, get_html, route, html_name):
        response = litestar_client.get(route)

        html = get_html(html_name)
        assert html == response.text


class TestHTMXTemplateCompatibility:
    """Tests for HTMXBlockTemplate compatibility with Template signature."""

    def test_drop_in_replacement(self):
        """
        Test that HTMXBlockTemplate can be used as drop-in replacement for Template.
        """
        # Both should work identically with single positional argument
        template = Template("test_template.html")
        htmx_template = HTMXBlockTemplate("test_template.html")
        assert template.template_name == htmx_template.template_name

    def test_backward_compatibility_kwargs(self):
        """Test backward compatibility with keyword arguments."""
        htmx_template = HTMXBlockTemplate(
            template_name="test_template.html", block_name="content"
        )
        assert htmx_template.template_name == "test_template.html"
        assert htmx_template.block_name == "content"

    def test_deprecation_warning_multiple_args(self):
        """
        Test that deprecation warning is issued for multiple positional arguments.
        """
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            HTMXBlockTemplate(
                "/some/url",
                "innerHTML",
                "#target",
                "myEvent",
                {"key": "value"},
                "settle",
                template_name="old_template.html",
            )
            assert len(w) > 0
            assert issubclass(w[0].category, DeprecationWarning)
            assert "multiple positional arguments" in str(w[0].message)

    def test_template_name_parameter_handling(self):
        """Test various ways of specifying template_name."""
        # Single positional argument should be treated as template_name
        single_arg = HTMXBlockTemplate("my_template.html")
        assert single_arg.template_name == "my_template.html"

        # Mixed usage
        mixed = HTMXBlockTemplate(
            "my_template.html", block_name="header", push_url="/test"
        )
        assert mixed.template_name == "my_template.html"
        assert mixed.block_name == "header"

    def test_no_positional_args_kwargs_only(self):
        """Test that kwargs-only usage works properly."""
        kwargs_only = HTMXBlockTemplate(
            template_name="kwargs_template.html",
            block_name="footer",
            push_url="/footer-url",
        )
        assert kwargs_only.template_name == "kwargs_template.html"
        assert kwargs_only.block_name == "footer"
