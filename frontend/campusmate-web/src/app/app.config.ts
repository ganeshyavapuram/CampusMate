import { ApplicationConfig, ErrorHandler, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { PreloadAllModules, provideRouter, withComponentInputBinding, withPreloading } from '@angular/router';

import { authInterceptor } from './core/auth/auth.interceptor';
import { AppErrorHandler } from './core/http/app-error-handler';
import { errorInterceptor } from './core/http/error.interceptor';
import { routes } from './routes/app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    // The other pages' code loads quietly after the first page, so moving between pages is quick on a phone
    // and still works, with a proper message, when the connection drops.
    provideRouter(routes, withComponentInputBinding(), withPreloading(PreloadAllModules)),
    provideHttpClient(withInterceptors([authInterceptor, errorInterceptor])),
    { provide: ErrorHandler, useClass: AppErrorHandler },
  ]
};
