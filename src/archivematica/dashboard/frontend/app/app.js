// Styles
import './app.css';
import './browser.css';
import 'font-awesome/css/font-awesome.min.css';
import 'angular-tree-control/css/tree-control.css';
import 'angular-tree-control/css/tree-control-attribute.css';

// Angular must be available to cache the partials
import 'angular';

// Partials
import transferBrowserTemplate from './front_page/transfer_browser.html';
import minimizeBarTemplate from './ui/minimize-bar.html';
import minimizePanelTemplate from './ui/minimize-panel.html';

// Third-party modules
import angular from 'angular';
import 'angular-gettext';
import 'angular-route';
import 'angular-route-segment';
import 'angular-tree-control/angular-tree-control.js';
import 'angular-tree-control/context-menu.js';
import 'angular-ui-validate';
import 'angular-ui-bootstrap';
import 'd3';
import 'moment';
import 'restangular';

// Controllers
import './alert/alert.controller.js';
import './browse/browse.controller';
import './header/header.controller';

// Directives
import './checklist/checklist.directive.js';
import './ui/ui.directive.js';

// Services
import './services/alert.service.js';
import './services/browse.service.js';
import './services/source_locations.service.js';
import './services/transfer_browser_transfer.service.js';

// Misc
import './components/version/interpolate-filter.js';
import './components/version/version-directive.js';
import './components/version/version.js';

// Declare app level module which depends on views, and components
module.exports = angular.module('dashboard', [
  'ngRoute',
  'gettext',
  'route-segment',
  'view-segment',
  'restangular',
  'treeControl',
  'ui.bootstrap',
  'ui.validate',
  'dashboard.version',
  'checklistDirective',
  'uiDirectives',
  'alertService',
  'alertController',
  'services.browse',
  'services.source_locations',
  'services.transfer_browser_transfer',
  'controllers.browse',
  'controllers.header',
]).

run(function ($window, gettextCatalog, $templateCache) {
    // Look up current language, fallback to English
    var currentLanguage;
    try {
      currentLanguage = $window.DashboardConfig.currentLanguage
    } catch (err) {
      currentLanguage = 'en';
    }
    gettextCatalog.setCurrentLanguage(currentLanguage);

    // Load translations
    for (let [langCode, translations] of Object.entries(require('./locale/translations.json'))) {
      gettextCatalog.setStrings(langCode, translations);
    }

    // Cache partials.
    $templateCache.put('front_page/transfer_browser.html', transferBrowserTemplate);
    $templateCache.put('ui/minimize-bar.html', minimizeBarTemplate);
    $templateCache.put('ui/minimize-panel.html', minimizePanelTemplate);
}).

// See https://code.angularjs.org/1.5.11/docs/api/ng/service/$http#cross-site-request-forgery-xsrf-protection
config(['$httpProvider', function($httpProvider) {
    $httpProvider.defaults.xsrfCookieName = 'csrftoken'
    $httpProvider.defaults.xsrfHeaderName = 'X-CSRFToken'
}]).

config(['RestangularProvider', function(RestangularProvider) {
  RestangularProvider.setRequestSuffix('/');
}]).

config(['$routeSegmentProvider', function($routeSegmentProvider) {
  $routeSegmentProvider.options.autoLoadTemplates = true;
  $routeSegmentProvider.options.strictMode = true;
}]).

controller('MainController', ['$scope', '$routeSegment', function($scope, $routeSegment) {
  $scope.$routeSegment = $routeSegment;
}]);
