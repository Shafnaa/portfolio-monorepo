import unittest
from unittest.mock import Mock, patch

from app import dependencies


class DependencyTests(unittest.TestCase):
    @patch.object(dependencies, "_graph", None)
    @patch("app.dependencies.build_graph")
    @patch("app.dependencies.get_settings")
    def test_graph_receives_portfolio_settings_once(self, settings, build):
        self.assertIs(dependencies.get_graph(), dependencies.get_graph())
        build.assert_called_once_with(settings.return_value.portfolio)

    @patch.object(dependencies, "_blog_service", None)
    @patch("app.dependencies.NotionService")
    @patch("app.dependencies.get_settings")
    def test_notion_receives_explicit_configuration(self, settings, notion):
        settings.return_value.notion = Mock(notion_api_token="token", notion_database_id="db")
        self.assertIs(dependencies.get_blog_service(), dependencies.get_blog_service())
        notion.assert_called_once_with(api_token="token", database_id="db")
