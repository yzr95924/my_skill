class ConfigStore:
    def save(self, config):
        raise NotImplementedError


class ReportStore:
    def save(self, report):
        raise NotImplementedError


def update_retry_config(store, retry_times):
    store.save({"retry_times": retry_times, "retry_interval": 10})


def save_report(store, report):
    store.save(report)