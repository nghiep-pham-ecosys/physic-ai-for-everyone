// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightLinksValidator from 'starlight-links-validator';

export default defineConfig({
  // Served by GitHub Pages as a project site. Internal links in content must
  // start with the base path; starlight-links-validator checks this.
  site: 'https://nghiep-pham-ecosys.github.io',
  base: '/physic-ai-for-everyone',
  integrations: [
    starlight({
      title: 'Physical AI for Everyone',
      // English is the default locale and is served at the root (ADR-2).
      defaultLocale: 'root',
      locales: {
        root: { label: 'English', lang: 'en' },
        vi: { label: 'Tiếng Việt', lang: 'vi' },
      },
      // Fails the build on broken internal links.
      plugins: [starlightLinksValidator()],
      // Architecture §5: one Lessons group per phase.
      sidebar: [
        {
          label: 'Start here',
          translations: { vi: 'Bắt đầu' },
          items: ['start-here/about', 'start-here/setup', 'start-here/how-to-use'],
        },
        {
          label: 'P1: Robot Body',
          translations: { vi: 'P1: Thân robot' },
          items: [
            'lessons/01-ros2-essentials',
            'lessons/02-tf2',
            'lessons/03-robot-description',
            'lessons/04-gazebo-world',
            'lessons/05-simulated-sensors',
          ],
        },
        {
          label: 'P2: Robot Brain: Navigation',
          translations: { vi: 'P2: Bộ não robot: Điều hướng' },
          items: ['lessons/06-odometry'],
        },
        {
          label: 'Reference',
          translations: { vi: 'Tham khảo' },
          items: ['reference/glossary'],
        },
        {
          label: 'Project',
          translations: { vi: 'Dự án' },
          items: ['project/roadmap', 'project/pai-bot-design', 'project/lesson-03-plan', 'project/phase-2-plan'],
        },
      ],
    }),
  ],
});
