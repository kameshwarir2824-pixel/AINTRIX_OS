frappe.pages['aintrix-home'].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('AINTRIX Home'), single_column: true });
    const region = document.createElement('section');
    region.className = 'aintrix-registry-actions';
    region.setAttribute('aria-label', __('Available modules'));
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Loading modules…');
    page.main.append(region, status);
    frappe.call({
        method: 'aintrix_os.aintrix_os.page.aintrix_home.aintrix_home.get_modules',
        type: 'GET',
        callback(response) {
            for (const module of response.message) {
                const link = document.createElement('a');
                link.className = 'btn btn-default';
                link.href = module.route || '/desk/' + frappe.router.slug(module.doctype);
                link.textContent = module.route ? __(module.label) : __('{0} ({1})', [module.label, module.total]);
                region.append(link);
                if (module.recent?.length) {
                    const latest = document.createElement('small');
                    latest.textContent = __('Last updated {0}', [frappe.datetime.str_to_user(module.recent[0].modified)]);
                    region.append(latest);
                }
            }
            status.textContent = region.childElementCount ? '' : __('No modules available.');
        },
        error() {
            status.textContent = __('Modules could not be loaded.');
        },
    });
};
